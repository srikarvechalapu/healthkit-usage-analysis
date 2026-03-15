"""Merge 3 source CSVs into unified_healthkit_adoption.csv."""

import pandas as pd
import os
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

app_store = pd.read_csv(os.path.join(DATA_DIR, "01_app_store_metadata.csv"))
forum = pd.read_csv(os.path.join(DATA_DIR, "02_developer_forum_threads.csv"))
github = pd.read_csv(os.path.join(DATA_DIR, "03_github_healthkit_repos.csv"))

print(f"App Store rows: {len(app_store)}")
print(f"Forum rows: {len(forum)}")
print(f"GitHub rows: {len(github)}")


def normalize_healthkit_types(series):
    """Explode semicolon-separated HealthKit type strings into flat lists."""
    all_types = []
    for val in series.dropna():
        types = [t.strip() for t in str(val).split(";") if t.strip()]
        all_types.extend(types)
    return all_types


def compute_adoption_metrics(app_store, forum, github):
    """Frequency counts and adoption score per HealthKit data type."""
    app_types = normalize_healthkit_types(app_store["healthkit_types_mentioned"])
    forum_types = normalize_healthkit_types(forum["healthkit_types_discussed"])
    github_types = normalize_healthkit_types(github["healthkit_types_used"])

    app_counts = Counter(app_types)
    forum_counts = Counter(forum_types)
    github_counts = Counter(github_types)

    all_types_set = set(app_counts) | set(forum_counts) | set(github_counts)

    metrics = []
    for hk_type in sorted(all_types_set):
        app_freq = app_counts.get(hk_type, 0)
        forum_freq = forum_counts.get(hk_type, 0)
        github_freq = github_counts.get(hk_type, 0)
        total_mentions = app_freq + forum_freq + github_freq
        source_count = sum([1 for f in [app_freq, forum_freq, github_freq] if f > 0])
        metrics.append({
            "healthkit_type": hk_type,
            "app_store_mentions": app_freq,
            "forum_mentions": forum_freq,
            "github_mentions": github_freq,
            "total_mentions": total_mentions,
            "sources_present": source_count,
            "adoption_score": round(
                (app_freq / len(app_store) * 40)
                + (forum_freq / len(forum) * 30)
                + (github_freq / len(github) * 30), 2
            ),
        })
    return pd.DataFrame(metrics)


def build_unified_rows(app_store, forum, github):
    """UNION-style merge of all three sources into one flat table."""
    rows = []

    for _, r in app_store.iterrows():
        for hk_type in str(r["healthkit_types_mentioned"]).split(";"):
            hk_type = hk_type.strip()
            if not hk_type:
                continue
            rows.append({
                "source": "app_store",
                "source_id": r["app_id"],
                "name": r["app_name"],
                "healthkit_type": hk_type,
                "category": r["category"],
                "date": r["date_updated"],
                "sentiment": None,
                "has_cycling": r.get("has_cycling_features", False),
                "popularity_metric": r["review_count"],
            })

    for _, r in forum.iterrows():
        for hk_type in str(r["healthkit_types_discussed"]).split(";"):
            hk_type = hk_type.strip()
            if not hk_type:
                continue
            rows.append({
                "source": "developer_forum",
                "source_id": r["thread_id"],
                "name": r["title"],
                "healthkit_type": hk_type,
                "category": r["category"],
                "date": r["post_date"],
                "sentiment": r["sentiment"],
                "has_cycling": r.get("is_wwdc23_related", False),
                "popularity_metric": r["reply_count"],
            })

    for _, r in github.iterrows():
        for hk_type in str(r["healthkit_types_used"]).split(";"):
            hk_type = hk_type.strip()
            if not hk_type:
                continue
            rows.append({
                "source": "github",
                "source_id": r["repo_id"],
                "name": r["repo_name"],
                "healthkit_type": hk_type,
                "category": r["language"],
                "date": r["last_updated"],
                "sentiment": None,
                "has_cycling": r.get("has_cycling_support", False),
                "popularity_metric": r["stars"],
            })

    return pd.DataFrame(rows)


# -- build adoption metrics
metrics = compute_adoption_metrics(app_store, forum, github)
print(f"\nUnique HealthKit types: {len(metrics)}")

# -- build unified dataset
unified = build_unified_rows(app_store, forum, github)

# -- save
out_path = os.path.join(DATA_DIR, "unified_healthkit_adoption.csv")
unified.to_csv(out_path, index=False)

# -- summary
print(f"\nRows: {len(unified)}")
print(f"Unique HealthKit types: {unified['healthkit_type'].nunique()}")
print(f"Sources: {unified['source'].nunique()}")
print(f"Date range: {unified['date'].min()} to {unified['date'].max()}")

top5 = metrics.nlargest(5, "total_mentions")
print("\nTop 5 HealthKit types:")
for _, row in top5.iterrows():
    print(f"  {row['healthkit_type']:<35} {row['total_mentions']:>4} mentions (score {row['adoption_score']})")

cycling_types = ["HKQuantityTypeCyclingSpeed", "HKQuantityTypeCyclingPower",
                 "HKQuantityTypeCyclingCadence", "HKQuantityTypeCyclingFTP"]
cycling_rows = unified[unified["healthkit_type"].isin(cycling_types)]
print(f"\nWWDC23 cycling type mentions: {len(cycling_rows)}")

print(f"\nSaved to: {out_path}")
