# Setup Guide

> How to reproduce the HealthKit Data Type Usage Analysis project.

---

## Prerequisites

- Python 3.9+
- pip (latest)
- Modern web browser (for dashboard)
- SQL engine: BigQuery, PostgreSQL, or SQLite
- Excel 2016+ (optional, for workbook)

---

## 1. Clone the Repository

```bash
git clone https://github.com/srikarvechalapu/healthkit-usage-analysis.git
cd healthkit-usage-analysis
```

## 2. Install Dependencies

```bash
pip install pandas beautifulsoup4 nltk requests openpyxl
```

## 3. Review Source Data

The `data/` directory has three source CSVs:

| File | Rows | Contents |
|------|------|----------|
| `01_app_store_metadata.csv` | 120 | App Store listings with HealthKit type mentions |
| `02_developer_forum_threads.csv` | 100 | Forum threads discussing HealthKit |
| `03_github_healthkit_repos.csv` | 80 | GitHub repos using HealthKit |

## 4. Run Sentiment Analysis

```bash
python scripts/sentiment_analysis.py
```

Applies VADER sentiment scoring to forum thread titles, replacing existing sentiment labels with computed values.

## 5. Build Unified Dataset

```bash
python scripts/create_unified_csv.py
```

Merges all three sources into `data/unified_healthkit_adoption.csv` (~1,200+ rows, 34 HealthKit types).

## 6. Export Excel Workbook

```bash
python scripts/export_excel_workbook.py
```

Creates `data/healthkit_analysis_workbook.xlsx` with 7 sheets.

## 7. Load SQL Scripts

Run in BigQuery (adapt syntax for PostgreSQL/SQLite as needed):

```
sql/unified_model.sql          → creates unified table
sql/data_quality_checks.sql    → 13 validation checks
sql/analytics_views.sql        → 3 analytical views
```

## 8. Open the Dashboard

```bash
start dashboard/healthkit_adoption_dashboard.html    # Windows
open dashboard/healthkit_adoption_dashboard.html     # macOS
```

Fully self-contained HTML with Chart.js — no server needed.

---

## Verification Checklist

```
[ ] 01_app_store_metadata.csv       → 120 rows
[ ] 02_developer_forum_threads.csv  → 100 rows
[ ] 03_github_healthkit_repos.csv   → 80 rows
[ ] unified_healthkit_adoption.csv  → ~1,200+ rows
[ ] healthkit_analysis_workbook.xlsx → 7 sheets
[ ] Dashboard loads with charts
[ ] SQL scripts run without errors
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `ModuleNotFoundError: pandas` | `pip install pandas` |
| CSV encoding errors | Ensure UTF-8 encoding |
| SQL syntax errors in PostgreSQL | Replace BigQuery-specific functions (COUNTIF, SAFE_DIVIDE) |
| Dashboard charts not rendering | Enable JavaScript; try another browser |

---

*Part of the HealthKit Data Type Usage Analysis project*
