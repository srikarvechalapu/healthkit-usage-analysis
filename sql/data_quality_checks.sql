-- ============================================================
-- DATA QUALITY CHECKS
-- HealthKit Data Type Usage Analysis
-- Run after unified_model.sql to validate data integrity
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- CHECK 1: Row counts per source table
-- Expected: app_store ~120, forum ~100, github ~80
-- ────────────────────────────────────────────────────────────
SELECT
    'Row Count Check' AS check_name,
    source,
    COUNT(DISTINCT source_id) AS distinct_source_records,
    COUNT(*) AS total_rows
FROM unified_healthkit_adoption
GROUP BY source
ORDER BY source;

-- ────────────────────────────────────────────────────────────
-- CHECK 2: NULL checks on critical columns — source
-- ────────────────────────────────────────────────────────────
SELECT
    'NULL Check: source' AS check_name,
    COUNT(*) AS null_count
FROM unified_healthkit_adoption
WHERE source IS NULL;

-- ────────────────────────────────────────────────────────────
-- CHECK 3: NULL checks on critical columns — source_id
-- ────────────────────────────────────────────────────────────
SELECT
    'NULL Check: source_id' AS check_name,
    COUNT(*) AS null_count
FROM unified_healthkit_adoption
WHERE source_id IS NULL;

-- ────────────────────────────────────────────────────────────
-- CHECK 4: NULL checks on critical columns — healthkit_type
-- ────────────────────────────────────────────────────────────
SELECT
    'NULL Check: healthkit_type' AS check_name,
    COUNT(*) AS null_count
FROM unified_healthkit_adoption
WHERE healthkit_type IS NULL
   OR TRIM(healthkit_type) = '';

-- ────────────────────────────────────────────────────────────
-- CHECK 5: NULL checks on critical columns — date
-- ────────────────────────────────────────────────────────────
SELECT
    'NULL Check: date' AS check_name,
    COUNT(*) AS null_count
FROM unified_healthkit_adoption
WHERE date IS NULL;

-- ────────────────────────────────────────────────────────────
-- CHECK 6: Duplicate detection — same source_id + healthkit_type
-- should not have exact duplicates
-- ────────────────────────────────────────────────────────────
SELECT
    'Duplicate Check' AS check_name,
    source,
    source_id,
    healthkit_type,
    COUNT(*) AS duplicate_count
FROM unified_healthkit_adoption
GROUP BY source, source_id, healthkit_type
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC
LIMIT 20;

-- ────────────────────────────────────────────────────────────
-- CHECK 7: Date range validation
-- All dates should fall between 2021-01-01 and 2025-12-31
-- ────────────────────────────────────────────────────────────
SELECT
    'Date Range Check' AS check_name,
    MIN(date) AS earliest_date,
    MAX(date) AS latest_date,
    COUNTIF(date < '2021-01-01') AS before_range,
    COUNTIF(date > '2025-12-31') AS after_range
FROM unified_healthkit_adoption;

-- ────────────────────────────────────────────────────────────
-- CHECK 8: Negative value check on popularity_metric
-- review_count, reply_count, stars should all be >= 0
-- ────────────────────────────────────────────────────────────
SELECT
    'Negative Value Check: popularity_metric' AS check_name,
    source,
    COUNT(*) AS negative_count
FROM unified_healthkit_adoption
WHERE popularity_metric < 0
GROUP BY source;

-- ────────────────────────────────────────────────────────────
-- CHECK 9: Valid HealthKit type prefixes
-- All types should start with HKQuantityType, HKCategoryType,
-- or HKWorkoutType
-- ────────────────────────────────────────────────────────────
SELECT
    'Invalid HK Type Prefix' AS check_name,
    healthkit_type,
    COUNT(*) AS occurrence_count
FROM unified_healthkit_adoption
WHERE healthkit_type NOT LIKE 'HKQuantityType%'
  AND healthkit_type NOT LIKE 'HKCategoryType%'
  AND healthkit_type NOT LIKE 'HKWorkoutType%'
GROUP BY healthkit_type
ORDER BY occurrence_count DESC;

-- ────────────────────────────────────────────────────────────
-- CHECK 10: Valid sentiment values
-- Should only be: positive, neutral, negative, or NULL
-- ────────────────────────────────────────────────────────────
SELECT
    'Invalid Sentiment Value' AS check_name,
    sentiment,
    COUNT(*) AS row_count
FROM unified_healthkit_adoption
WHERE sentiment IS NOT NULL
  AND sentiment NOT IN ('positive', 'neutral', 'negative')
GROUP BY sentiment;

-- ────────────────────────────────────────────────────────────
-- CHECK 11: Valid source values
-- Should only be: app_store, developer_forum, github
-- ────────────────────────────────────────────────────────────
SELECT
    'Invalid Source Value' AS check_name,
    source,
    COUNT(*) AS row_count
FROM unified_healthkit_adoption
WHERE source NOT IN ('app_store', 'developer_forum', 'github')
GROUP BY source;

-- ────────────────────────────────────────────────────────────
-- CHECK 12: Category completeness
-- Every row should have a non-empty category
-- ────────────────────────────────────────────────────────────
SELECT
    'NULL/Empty Category Check' AS check_name,
    source,
    COUNT(*) AS missing_category_count
FROM unified_healthkit_adoption
WHERE category IS NULL
   OR TRIM(category) = ''
GROUP BY source;

-- ────────────────────────────────────────────────────────────
-- CHECK 13: WWDC23 cycling types should only appear after
-- announcement date (2023-06-05) — flag any earlier mentions
-- ────────────────────────────────────────────────────────────
SELECT
    'WWDC23 Type Pre-Announcement Check' AS check_name,
    healthkit_type,
    date,
    source,
    source_id
FROM unified_healthkit_adoption
WHERE healthkit_type IN (
    'HKQuantityTypeCyclingSpeed',
    'HKQuantityTypeCyclingPower',
    'HKQuantityTypeCyclingCadence',
    'HKQuantityTypeCyclingFTP'
)
AND date < '2023-06-05'
ORDER BY date
LIMIT 20;
