"""
scrape_github_repos.py
Real GitHub API scraper for HealthKit repositories.

Searches GitHub for repos mentioning HealthKit, fetches README content,
and regex-matches HealthKit data type strings.

Usage:
    python scripts/scrape_github_repos.py

Optional: Set GITHUB_TOKEN environment variable for higher rate limits.
"""

import csv
import os
import re
import sys
import time
import base64
import json
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# HealthKit types to search for in README content
HEALTHKIT_TYPES = [
    "HKQuantityTypeStepCount", "HKQuantityTypeHeartRate",
    "HKQuantityTypeActiveEnergyBurned", "HKQuantityTypeDistanceWalkingRunning",
    "HKQuantityTypeBasalEnergyBurned", "HKQuantityTypeFlightsClimbed",
    "HKQuantityTypeBodyMass", "HKQuantityTypeBodyMassIndex",
    "HKQuantityTypeBodyFatPercentage", "HKQuantityTypeHeight",
    "HKQuantityTypeOxygenSaturation", "HKQuantityTypeBloodPressureSystolic",
    "HKQuantityTypeBloodPressureDiastolic", "HKQuantityTypeBloodGlucose",
    "HKQuantityTypeRespiratoryRate", "HKQuantityTypeRestingHeartRate",
    "HKQuantityTypeWalkingHeartRateAverage", "HKQuantityTypeVO2Max",
    "HKQuantityTypeDistanceCycling", "HKQuantityTypeDistanceSwimming",
    "HKCategoryTypeSleepAnalysis",
    "HKWorkoutTypeRunning", "HKWorkoutTypeCycling",
    "HKWorkoutTypeSwimming", "HKWorkoutTypeYoga", "HKWorkoutTypeHIIT",
    "HKQuantityTypeAppleExerciseTime", "HKQuantityTypeAppleStandTime",
    "HKQuantityTypeDietaryWater", "HKQuantityTypeDietaryEnergyConsumed",
    # WWDC23 cycling types
    "HKQuantityTypeCyclingSpeed", "HKQuantityTypeCyclingPower",
    "HKQuantityTypeCyclingCadence", "HKQuantityTypeCyclingFTP",
]

WWDC23_CYCLING = {
    "HKQuantityTypeCyclingSpeed", "HKQuantityTypeCyclingPower",
    "HKQuantityTypeCyclingCadence", "HKQuantityTypeCyclingFTP",
}


def github_request(url, token=None):
    """Make a GitHub API request with optional authentication."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "healthkit-usage-analysis"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, headers=headers)
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as e:
        if e.code == 403:
            print(f"  Rate limited. Waiting 60s...")
            time.sleep(60)
            with urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        raise


def search_repos(query, token=None, max_pages=4):
    """Search GitHub repos and paginate results."""
    repos = []
    for page in range(1, max_pages + 1):
        url = f"https://api.github.com/search/repositories?q={query}&sort=stars&per_page=30&page={page}"
        print(f"  Fetching page {page}...")
        data = github_request(url, token)
        items = data.get("items", [])
        if not items:
            break
        repos.extend(items)
        time.sleep(3)  # Respect rate limits
    return repos


def fetch_readme(owner, repo, token=None):
    """Fetch and decode a repo's README content."""
    url = f"https://api.github.com/repos/{owner}/{repo}/readme"
    try:
        data = github_request(url, token)
        content = data.get("content", "")
        if content:
            return base64.b64decode(content).decode("utf-8", errors="replace")
    except (HTTPError, URLError):
        pass
    return ""


def find_healthkit_types(text):
    """Find HealthKit type strings in text."""
    found = []
    for hk_type in HEALTHKIT_TYPES:
        # Match the type identifier in various forms
        pattern = re.escape(hk_type).replace("HKQuantityType", r"HKQuantityType(?:Identifier)?")
        if re.search(hk_type, text):
            found.append(hk_type)
    # Also try shorter forms (e.g., .stepCount, .heartRate)
    short_map = {
        "stepCount": "HKQuantityTypeStepCount",
        "heartRate": "HKQuantityTypeHeartRate",
        "activeEnergyBurned": "HKQuantityTypeActiveEnergyBurned",
        "cyclingPower": "HKQuantityTypeCyclingPower",
        "cyclingSpeed": "HKQuantityTypeCyclingSpeed",
        "cyclingCadence": "HKQuantityTypeCyclingCadence",
        "cyclingFunctionalThresholdPower": "HKQuantityTypeCyclingFTP",
        "sleepAnalysis": "HKCategoryTypeSleepAnalysis",
        "vo2Max": "HKQuantityTypeVO2Max",
    }
    for short, full in short_map.items():
        if re.search(r"\." + short + r"\b", text) and full not in found:
            found.append(full)
    return found


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        print("Using GITHUB_TOKEN for authentication (higher rate limits).")
    else:
        print("No GITHUB_TOKEN found. Using unauthenticated requests (lower rate limits).")
        print("Set GITHUB_TOKEN env var for better results.\n")

    # Search queries to cover broad range of HealthKit repos
    queries = [
        "HealthKit+language:swift",
        "HealthKit+workout+tracker",
        "apple+health+kit+cycling",
    ]

    all_repos = {}
    for q in queries:
        print(f"\nSearching: {q}")
        repos = search_repos(q, token, max_pages=3)
        for r in repos:
            full_name = r["full_name"]
            if full_name not in all_repos:
                all_repos[full_name] = r

    print(f"\nFound {len(all_repos)} unique repos. Fetching READMEs...")

    rows = []
    for i, (full_name, repo) in enumerate(all_repos.items()):
        owner, name = full_name.split("/", 1)
        print(f"  [{i+1}/{len(all_repos)}] {full_name}")

        readme = fetch_readme(owner, name, token)
        hk_types = find_healthkit_types(readme + " " + (repo.get("description") or ""))

        if not hk_types:
            # Skip repos where we couldn't find any HealthKit types
            continue

        has_cycling = any(t in WWDC23_CYCLING for t in hk_types)
        mentions_wwdc23 = "wwdc23" in readme.lower() or "wwdc 2023" in readme.lower() or "wwdc2023" in readme.lower()

        rows.append({
            "repo_id": f"REPO{repo['id']}",
            "repo_name": name,
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "last_updated": (repo.get("pushed_at") or repo.get("updated_at", ""))[:10],
            "healthkit_types_used": "; ".join(hk_types),
            "language": repo.get("language") or "Unknown",
            "has_cycling_support": has_cycling,
            "readme_mentions_wwdc23": mentions_wwdc23,
        })

        time.sleep(1.5)  # Polite delay between README fetches

    if not rows:
        print("\nNo repos with identifiable HealthKit types found.")
        print("This may be due to rate limiting. Try setting GITHUB_TOKEN.")
        sys.exit(1)

    # Write CSV
    out_path = os.path.join(DATA_DIR, "03_github_healthkit_repos.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nWrote {len(rows)} repos -> {out_path}")
    print(f"Repos with cycling support: {sum(1 for r in rows if r['has_cycling_support'])}")
    print(f"Repos mentioning WWDC23: {sum(1 for r in rows if r['readme_mentions_wwdc23'])}")


if __name__ == "__main__":
    main()
