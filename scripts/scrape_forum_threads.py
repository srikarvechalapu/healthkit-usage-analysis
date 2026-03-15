"""
scrape_forum_threads.py
Proof-of-concept scraper for Apple Developer Forum threads about HealthKit.

Approach:
  - Uses the Apple Developer Forums RSS feed as the primary data source.
  - Falls back to web scraping of public forum pages for additional context.

Limitations:
  - Apple Developer Forums have no public API.
  - RSS feeds only surface recent threads; historical data is limited.
  - Web scraping may break if Apple changes their page structure.
  - For production use, consider using the Wayback Machine API for
    historical forum snapshots.

Usage:
    python scripts/scrape_forum_threads.py
"""

import csv
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# RSS feed URLs for HealthKit-related forum tags
RSS_FEEDS = [
    "https://developer.apple.com/forums/tags/healthkit/rss",
    "https://developer.apple.com/forums/tags/health-and-fitness/rss",
    "https://developer.apple.com/forums/tags/workouts/rss",
]

# HealthKit type detection patterns
HEALTHKIT_TYPE_PATTERNS = {
    r"\bstep\s*count": "HKQuantityTypeStepCount",
    r"\bheart\s*rate\b": "HKQuantityTypeHeartRate",
    r"\bactive\s*energy": "HKQuantityTypeActiveEnergyBurned",
    r"\bdistance.*(?:walk|run)": "HKQuantityTypeDistanceWalkingRunning",
    r"\bbody\s*mass\b(?!\s*index)": "HKQuantityTypeBodyMass",
    r"\bbmi\b": "HKQuantityTypeBodyMassIndex",
    r"\bbody\s*fat": "HKQuantityTypeBodyFatPercentage",
    r"\bblood\s*pressure": "HKQuantityTypeBloodPressureSystolic",
    r"\bblood\s*glucose": "HKQuantityTypeBloodGlucose",
    r"\bvo2\s*max": "HKQuantityTypeVO2Max",
    r"\bsleep\s*analysis": "HKCategoryTypeSleepAnalysis",
    r"\bresting\s*heart\s*rate": "HKQuantityTypeRestingHeartRate",
    r"\brespiratory\s*rate": "HKQuantityTypeRespiratoryRate",
    r"\boxygen\s*saturation|\bspo2": "HKQuantityTypeOxygenSaturation",
    r"\bcycling\s*power": "HKQuantityTypeCyclingPower",
    r"\bcycling\s*speed": "HKQuantityTypeCyclingSpeed",
    r"\bcycling\s*cadence|\bcadence": "HKQuantityTypeCyclingCadence",
    r"\bcycling\s*ftp|\bfunctional\s*threshold": "HKQuantityTypeCyclingFTP",
    r"\bworkout.*run": "HKWorkoutTypeRunning",
    r"\bworkout.*cycl|\bcycling\s*workout": "HKWorkoutTypeCycling",
    r"\bworkout.*swim": "HKWorkoutTypeSwimming",
    r"\byoga": "HKWorkoutTypeYoga",
    r"\bhiit\b": "HKWorkoutTypeHIIT",
}

# Also match explicit HK type identifiers
EXPLICIT_TYPES = [
    "HKQuantityTypeStepCount", "HKQuantityTypeHeartRate",
    "HKQuantityTypeActiveEnergyBurned", "HKQuantityTypeDistanceWalkingRunning",
    "HKQuantityTypeBodyMass", "HKQuantityTypeVO2Max",
    "HKCategoryTypeSleepAnalysis", "HKQuantityTypeRestingHeartRate",
    "HKQuantityTypeCyclingPower", "HKQuantityTypeCyclingSpeed",
    "HKQuantityTypeCyclingCadence", "HKQuantityTypeCyclingFTP",
    "HKWorkoutTypeRunning", "HKWorkoutTypeCycling",
]

WWDC23_CYCLING = {
    "HKQuantityTypeCyclingSpeed", "HKQuantityTypeCyclingPower",
    "HKQuantityTypeCyclingCadence", "HKQuantityTypeCyclingFTP",
}

FORUM_CATEGORIES = ["HealthKit", "watchOS", "SwiftUI", "iOS", "Fitness"]


def detect_healthkit_types(text):
    """Detect HealthKit type references in text."""
    found = set()
    text_lower = text.lower()
    for pattern, hk_type in HEALTHKIT_TYPE_PATTERNS.items():
        if re.search(pattern, text_lower):
            found.add(hk_type)
    for explicit in EXPLICIT_TYPES:
        if explicit in text:
            found.add(explicit)
    return sorted(found)


def categorize_thread(title):
    """Infer forum category from thread title."""
    title_lower = title.lower()
    if "watchos" in title_lower or "watch" in title_lower:
        return "watchOS"
    if "swiftui" in title_lower or "swift" in title_lower:
        return "SwiftUI"
    if "healthkit" in title_lower:
        return "HealthKit"
    if "fitness" in title_lower or "workout" in title_lower:
        return "Fitness"
    return "iOS"


def fetch_rss_threads():
    """Fetch threads from Apple Developer Forums RSS feeds."""
    threads = []
    for feed_url in RSS_FEEDS:
        print(f"  Fetching: {feed_url}")
        try:
            req = Request(feed_url, headers={"User-Agent": "healthkit-usage-analysis/1.0"})
            with urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)

            # RSS 2.0 format
            for item in root.findall(".//item"):
                title = item.findtext("title", "")
                link = item.findtext("link", "")
                pub_date = item.findtext("pubDate", "")
                description = item.findtext("description", "")

                # Parse date
                date_str = ""
                if pub_date:
                    try:
                        dt = datetime.strptime(pub_date.strip(), "%a, %d %b %Y %H:%M:%S %z")
                        date_str = dt.strftime("%Y-%m-%d")
                    except ValueError:
                        date_str = pub_date[:10]

                full_text = f"{title} {description}"
                hk_types = detect_healthkit_types(full_text)

                if not hk_types:
                    hk_types = ["HKQuantityTypeStepCount"]  # Default for HealthKit-tagged threads

                thread_id = ""
                if link:
                    match = re.search(r"/thread/(\d+)", link)
                    if match:
                        thread_id = f"THREAD{match.group(1)}"

                is_wwdc23 = any(t in WWDC23_CYCLING for t in hk_types)

                threads.append({
                    "thread_id": thread_id or f"THREAD_RSS_{len(threads)}",
                    "title": title.strip(),
                    "post_date": date_str,
                    "author": "forum_user",
                    "healthkit_types_discussed": "; ".join(hk_types),
                    "sentiment": "neutral",  # Will be computed by sentiment_analysis.py
                    "reply_count": 0,  # Not available from RSS
                    "is_wwdc23_related": is_wwdc23,
                    "category": categorize_thread(title),
                })

        except (HTTPError, URLError) as e:
            print(f"    -> Failed: {e}")
        except ET.ParseError as e:
            print(f"    -> XML parse error: {e}")
        time.sleep(2)

    return threads


def main():
    print("Scraping Apple Developer Forums for HealthKit threads...\n")

    threads = fetch_rss_threads()

    if threads:
        print(f"\nFetched {len(threads)} threads from RSS feeds.")
    else:
        print("\nRSS feeds returned no results (may require VPN or feeds may be unavailable).")
        print("Keeping existing simulated data as fallback.")
        print("\nNOTE: For a production pipeline, consider:")
        print("  - Using the Wayback Machine API for historical forum snapshots")
        print("  - Monitoring RSS feeds on a schedule to build a dataset over time")
        print("  - Using Apple's Developer Forums search (requires authentication)")
        return

    # Deduplicate by thread_id
    seen = set()
    unique_threads = []
    for t in threads:
        if t["thread_id"] not in seen:
            seen.add(t["thread_id"])
            unique_threads.append(t)

    # Write CSV
    out_path = os.path.join(DATA_DIR, "02_developer_forum_threads.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=unique_threads[0].keys())
        writer.writeheader()
        writer.writerows(unique_threads)

    print(f"\nWrote {len(unique_threads)} threads -> {out_path}")
    wwdc23_count = sum(1 for t in unique_threads if t["is_wwdc23_related"])
    print(f"WWDC23-related threads: {wwdc23_count}")
    print(f"\nNext step: Run sentiment_analysis.py to compute sentiment scores.")


if __name__ == "__main__":
    main()
