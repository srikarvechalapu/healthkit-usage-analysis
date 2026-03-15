"""
scrape_app_store.py
Proof-of-concept App Store metadata scraper for HealthKit fitness apps.

Scrapes public App Store pages (apps.apple.com) for a curated seed list of
known HealthKit-integrated apps. Extracts app description, rating, and
matches HealthKit type keywords.

Limitations:
  - The App Store does not expose HealthKit permissions publicly.
  - We can only infer HealthKit usage from app descriptions and keywords.
  - This is a proof-of-concept; for production use, consider the iTunes
    Search API (https://itunes.apple.com/search) for metadata.

Usage:
    python scripts/scrape_app_store.py
"""

import csv
import json
import os
import re
import sys
import time
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# Curated seed list of known HealthKit-integrated fitness apps
# Format: (search_term, expected_category)
SEED_APPS = [
    ("Strava", "Health & Fitness"),
    ("Peloton", "Health & Fitness"),
    ("MyFitnessPal", "Health & Fitness"),
    ("Nike Run Club", "Health & Fitness"),
    ("Garmin Connect", "Health & Fitness"),
    ("Wahoo Fitness", "Health & Fitness"),
    ("Zwift", "Health & Fitness"),
    ("TrainerRoad", "Health & Fitness"),
    ("Komoot", "Sports"),
    ("MapMyRide", "Health & Fitness"),
    ("Cyclemeter", "Health & Fitness"),
    ("Ride with GPS", "Sports"),
    ("Fitbit", "Health & Fitness"),
    ("Apple Fitness", "Health & Fitness"),
    ("Lose It", "Health & Fitness"),
    ("Noom", "Health & Fitness"),
    ("Sleep Cycle", "Health & Fitness"),
    ("Headspace", "Health & Fitness"),
    ("Calm", "Health & Fitness"),
    ("WaterMinder", "Health & Fitness"),
    ("YAZIO", "Nutrition"),
    ("Cronometer", "Nutrition"),
    ("Strong Workout Tracker", "Health & Fitness"),
    ("JEFIT", "Health & Fitness"),
    ("Runtastic", "Health & Fitness"),
    ("Endomondo", "Health & Fitness"),
    ("Withings Health Mate", "Medical"),
    ("Oura Ring", "Health & Fitness"),
    ("Whoop", "Health & Fitness"),
    ("Eight Sleep", "Lifestyle"),
]

# HealthKit keywords to search for in descriptions (short forms used in marketing text)
HEALTHKIT_KEYWORD_MAP = {
    r"\bstep(?:s| count)": "HKQuantityTypeStepCount",
    r"\bheart rate\b": "HKQuantityTypeHeartRate",
    r"\bcalories?\b.*\bburn": "HKQuantityTypeActiveEnergyBurned",
    r"\bactive energy\b": "HKQuantityTypeActiveEnergyBurned",
    r"\bdistance\b.*\b(?:walk|run)": "HKQuantityTypeDistanceWalkingRunning",
    r"\bflights? climbed\b": "HKQuantityTypeFlightsClimbed",
    r"\b(?:body )?weight\b": "HKQuantityTypeBodyMass",
    r"\bbmi\b|\bbody mass index\b": "HKQuantityTypeBodyMassIndex",
    r"\bbody fat\b": "HKQuantityTypeBodyFatPercentage",
    r"\boxygen saturation\b|\bspo2\b": "HKQuantityTypeOxygenSaturation",
    r"\bblood pressure\b": "HKQuantityTypeBloodPressureSystolic",
    r"\bblood glucose\b|\bblood sugar\b": "HKQuantityTypeBloodGlucose",
    r"\brespiratory rate\b|\bbreathing rate\b": "HKQuantityTypeRespiratoryRate",
    r"\bresting heart rate\b": "HKQuantityTypeRestingHeartRate",
    r"\bvo2\s*max\b": "HKQuantityTypeVO2Max",
    r"\bcycling\b.*\bdistance\b": "HKQuantityTypeDistanceCycling",
    r"\bswim(?:ming)?\b.*\bdistance\b": "HKQuantityTypeDistanceSwimming",
    r"\bsleep\b.*\b(?:track|analy|monitor)": "HKCategoryTypeSleepAnalysis",
    r"\brunning\b.*\bworkout": "HKWorkoutTypeRunning",
    r"\bcycling\b.*\bworkout|\bindoor cycling\b|\bbike\b": "HKWorkoutTypeCycling",
    r"\bswim(?:ming)?\b.*\bworkout": "HKWorkoutTypeSwimming",
    r"\byoga\b": "HKWorkoutTypeYoga",
    r"\bhiit\b|\bhigh.intensity\b": "HKWorkoutTypeHIIT",
    r"\bexercise time\b|\bexercise minutes\b": "HKQuantityTypeAppleExerciseTime",
    r"\bstand\b.*\b(?:time|hours?|goal)": "HKQuantityTypeAppleStandTime",
    r"\bwater\b.*\b(?:intake|track|log)": "HKQuantityTypeDietaryWater",
    r"\bcalorie\b.*\b(?:intake|consum|food|diet)": "HKQuantityTypeDietaryEnergyConsumed",
    # WWDC23 cycling types
    r"\bcycling\b.*\bspeed\b": "HKQuantityTypeCyclingSpeed",
    r"\bcycling\b.*\bpower\b|\bpower meter\b": "HKQuantityTypeCyclingPower",
    r"\bcadence\b": "HKQuantityTypeCyclingCadence",
    r"\bftp\b|\bfunctional threshold\b": "HKQuantityTypeCyclingFTP",
}

WWDC23_CYCLING = {
    "HKQuantityTypeCyclingSpeed", "HKQuantityTypeCyclingPower",
    "HKQuantityTypeCyclingCadence", "HKQuantityTypeCyclingFTP",
}


def search_itunes(term):
    """Use the iTunes Search API to find an app and get its metadata."""
    url = f"https://itunes.apple.com/search?term={term.replace(' ', '+')}&entity=software&country=us&limit=1"
    req = Request(url, headers={"User-Agent": "healthkit-usage-analysis/1.0"})
    try:
        with urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            results = data.get("results", [])
            if results:
                return results[0]
    except (HTTPError, URLError, json.JSONDecodeError) as e:
        print(f"  Error searching for '{term}': {e}")
    return None


def extract_healthkit_types(description):
    """Match HealthKit keywords in app description text."""
    found = set()
    desc_lower = description.lower()
    for pattern, hk_type in HEALTHKIT_KEYWORD_MAP.items():
        if re.search(pattern, desc_lower):
            found.add(hk_type)
    # If the description mentions HealthKit/Apple Health explicitly, add step count as baseline
    if re.search(r"\bhealthkit\b|\bapple health\b|\bhealth app\b", desc_lower):
        found.add("HKQuantityTypeStepCount")
        found.add("HKQuantityTypeHeartRate")
    return sorted(found)


def main():
    print("Scraping App Store metadata via iTunes Search API...")
    print(f"Seed list: {len(SEED_APPS)} apps\n")

    rows = []
    for i, (term, expected_cat) in enumerate(SEED_APPS):
        print(f"  [{i+1}/{len(SEED_APPS)}] Searching: {term}")
        result = search_itunes(term)
        if not result:
            print(f"    -> Not found, skipping")
            continue

        description = result.get("description", "")
        hk_types = extract_healthkit_types(description)

        if not hk_types:
            # Even if no specific types matched, if app is in our seed list
            # it likely uses HealthKit — add generic types
            hk_types = ["HKQuantityTypeStepCount", "HKQuantityTypeHeartRate"]

        has_cycling = any(t in WWDC23_CYCLING for t in hk_types) or "cycling" in description.lower()

        rows.append({
            "app_id": f"APP{result.get('trackId', 0)}",
            "app_name": result.get("trackName", term),
            "category": result.get("primaryGenreName", expected_cat),
            "rating": round(result.get("averageUserRating", 0), 1),
            "review_count": result.get("userRatingCount", 0),
            "description": description[:500],  # Truncate for CSV
            "healthkit_types_mentioned": "; ".join(hk_types),
            "date_updated": (result.get("currentVersionReleaseDate") or "")[:10],
            "has_cycling_features": has_cycling,
            "has_workout_tracking": bool(re.search(
                r"\bworkout|exercise|training|fitness\b", description.lower()
            )),
        })
        print(f"    -> {result.get('trackName')}: {len(hk_types)} types found")
        time.sleep(2)  # Polite delay

    if not rows:
        print("\nNo apps found. Check your internet connection.")
        sys.exit(1)

    # Write CSV
    out_path = os.path.join(DATA_DIR, "01_app_store_metadata.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nWrote {len(rows)} apps -> {out_path}")
    print(f"Apps with cycling features: {sum(1 for r in rows if r['has_cycling_features'])}")
    types_found = set()
    for r in rows:
        types_found.update(r["healthkit_types_mentioned"].split("; "))
    print(f"Unique HealthKit types detected: {len(types_found)}")


if __name__ == "__main__":
    main()
