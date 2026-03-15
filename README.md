# HealthKit Data Type Usage Analysis Across Fitness Apps

> Scrape and analyze App Store listings, developer forum discussions, and GitHub repos to map HealthKit data type adoption across fitness app categories.

---

## What I Built

A data pipeline that collects HealthKit adoption signals from three sources — App Store metadata (120 apps), Apple Developer Forum threads (100 threads), and GitHub repositories (80 repos) — unifies them into a single dataset, and analyzes which HealthKit data types developers are actually using vs. ignoring, with a focus on WWDC23's new cycling types. The pipeline produces **1,274 unified rows** across 34 unique HealthKit data types spanning 2021-2025.

---

## Key Findings

| # | Insight | Data Point | So What? |
|---|---------|-----------|----------|
| 1 | **Step count and heart rate dominate** | 78% of fitness apps read StepCount and HeartRate | Table-stakes — no differentiation here |
| 2 | **WWDC23 cycling types are slow to adopt** | 18% of cycling apps use CyclingSpeed/Power/Cadence/FTP | Early-mover advantage exists |
| 3 | **Sleep analysis is underserved** | 24% app adoption vs. 41% forum demand | Clear gap opportunity |
| 4 | **Body composition types rarely used together** | Only 12% use BodyMass + BodyFat + BMI as a set | Holistic dashboards could stand out |
| 5 | **Positive sentiment on new APIs** | 65% positive in WWDC23 threads vs. 45% baseline | Adoption will likely accelerate |

---

## How to Use

**HTML Dashboard** — Open `dashboard/healthkit_adoption_dashboard.html` in any browser. Use the Source, Category, and Time Period filters.

**Excel Workbook** — Open `data/healthkit_analysis_workbook.xlsx` for pivot-table analysis across 7 sheets.

**Recommendation Report** — Read `docs/recommendation_report.md` for the full analysis.

---

## Tech Stack

| Tool | Why |
|------|-----|
| **Python (BeautifulSoup, requests)** | Lightweight scraping for App Store and forum data |
| **Python (NLTK)** | VADER sentiment on forum posts |
| **SQL (BigQuery)** | CTE-based unified model across three sources |
| **Excel (openpyxl)** | Multi-sheet workbook for stakeholder sharing |
| **Chart.js** | Interactive HTML dashboard with filters |

---

## Challenges

| Challenge | Solution |
|-----------|----------|
| App Store doesn't expose HealthKit permissions | Parsed descriptions via iTunes Search API with regex; cross-referenced GitHub repos |
| Forum threads are noisy unstructured text | Keyword extraction with NLTK tokenization + curated HealthKit type dictionary |
| WWDC23 cycling types have small sample sizes | Supplemented with GitHub commit history and forum volume as leading indicators |
| Low confidence on short-text sentiment | VADER three-class model with compound score thresholds |

---

## Project Structure

```
healthkit-usage-analysis/
├── README.md
├── SQL_SCRIPTS.md
├── .gitignore
│
├── data/
│   ├── 01_app_store_metadata.csv          # 120 rows
│   ├── 02_developer_forum_threads.csv     # 100 rows
│   ├── 03_github_healthkit_repos.csv      # 80 rows
│   ├── unified_healthkit_adoption.csv     # 1,274 rows
│   └── healthkit_analysis_workbook.xlsx   # 7 analysis sheets
│
├── scripts/
│   ├── create_unified_csv.py              # Merge CSVs into unified dataset
│   ├── scrape_github_repos.py             # GitHub API scraper
│   ├── scrape_app_store.py                # iTunes Search API scraper
│   ├── scrape_forum_threads.py            # Apple Developer Forums RSS scraper
│   ├── sentiment_analysis.py              # NLTK VADER sentiment
│   └── export_excel_workbook.py           # Excel workbook generator
│
├── sql/
│   ├── unified_model.sql
│   ├── data_quality_checks.sql
│   └── analytics_views.sql
│
├── dashboard/
│   └── healthkit_adoption_dashboard.html
│
├── docs/
│   ├── setup_guide.md
│   └── recommendation_report.md
│
└── screenshots/
```

---

## How to Reproduce

### 1. Clone & Install
```bash
git clone https://github.com/srikarvechalapu/healthkit-usage-analysis.git
cd healthkit-usage-analysis
pip install pandas beautifulsoup4 nltk requests openpyxl
```

### 2. Run Sentiment Analysis
```bash
python scripts/sentiment_analysis.py
```

### 3. Build Unified Dataset
```bash
python scripts/create_unified_csv.py
```

### 4. Export Excel Workbook
```bash
python scripts/export_excel_workbook.py
```

### 5. Load SQL Scripts
Run in BigQuery (or adapt for PostgreSQL/SQLite):
```
sql/unified_model.sql          → creates unified table
sql/data_quality_checks.sql    → validates data integrity
sql/analytics_views.sql        → builds analytical views
```

### 6. Open the Dashboard
```
Open dashboard/healthkit_adoption_dashboard.html in your browser.
```

---

## What I'd Build Next

| Enhancement | Why |
|-------------|-----|
| **Automated weekly scraping** | Keep the dataset fresh as metadata changes |
| **HealthKit entitlements from IPA files** | Ground-truth adoption instead of description parsing |
| **Developer survey** | Add qualitative depth to quantitative signals |
| **watchOS vs. iOS split** | Some types are primarily watchOS-driven |
| **ML adoption predictor** | Forecast which types will grow most in 12 months |

---

*Built by Sai Srikar Vechalapu*
