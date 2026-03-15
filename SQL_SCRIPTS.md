# SQL Pipeline Documentation

> SQL scripts for building, validating, and analyzing the HealthKit adoption data model.

---

## Pipeline

```
  01_app_store       02_developer_forum     03_github_healthkit
  _metadata.csv      _threads.csv           _repos.csv
       │                   │                      │
       └───────────────────┼──────────────────────┘
                           │
                   unified_model.sql
                  (CTE + UNION ALL)
                           │
              ┌────────────┼────────────┐
              │                         │
    data_quality_checks.sql    analytics_views.sql
      13 validation checks       3 analytical views
```

---

## Scripts

### `sql/unified_model.sql`

| What | Details |
|------|---------|
| Purpose | Create unified table from 3 normalized sources |
| Method | CTEs per source + UNION ALL into common schema |
| Output | `unified_healthkit_adoption` table |
| Fields | source, source_id, name, healthkit_type, category, date, sentiment, has_cycling, popularity_metric |

### `sql/data_quality_checks.sql`

| What | Details |
|------|---------|
| Purpose | Validate data integrity across unified dataset |
| Checks | 13 total: row counts, NULL checks, duplicates, date ranges, negative values, valid HealthKit prefixes, sentiment values, categories |
| Expected | All checks return 0 anomalies |

### `sql/analytics_views.sql`

| What | Details |
|------|---------|
| Purpose | Build reusable analytical views |
| Views | `vw_healthkit_type_adoption` — frequency by type and source |
| | `vw_sentiment_by_category` — sentiment distribution by category |
| | `vw_wwdc23_adoption_trends` — pre vs. post WWDC23 cycling adoption |

---

## Execution Order

```
1. unified_model.sql          → create tables and load data
2. data_quality_checks.sql    → validate integrity (expect 0 anomalies)
3. analytics_views.sql        → build analytical views
```

---

## Expected Outputs

| Query / View | Expected Result |
|-------------|-----------------|
| Row count on unified table | ~1,200+ rows |
| Unique HealthKit types | 34 |
| Source count | 3 (app_store, developer_forum, github) |
| Data quality checks | 0 anomalies across all 13 checks |
| vw_healthkit_type_adoption | 34 rows, one per type |
| vw_sentiment_by_category | Rows per category x sentiment class |
| vw_wwdc23_adoption_trends | Pre/post counts for 4 cycling types |

---

## Platform Notes

Scripts target BigQuery SQL. For PostgreSQL or SQLite:
- Replace `COUNTIF(cond)` with `COUNT(*) FILTER (WHERE cond)`
- Replace `SAFE_DIVIDE(a, b)` with `CASE WHEN b = 0 THEN NULL ELSE a::float / b END`
- Replace `PARSE_DATE` with platform date parsing
- Remove backtick table references

---

*Part of the HealthKit Data Type Usage Analysis project*
