-- ============================================================
-- UNIFIED DATA MODEL
-- HealthKit Data Type Usage Analysis
-- Combines App Store, Developer Forum, and GitHub sources
-- into a single analytical table
-- Target: BigQuery (adjust syntax for other platforms)
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- STEP 1: Create the unified table
-- ────────────────────────────────────────────────────────────
CREATE OR REPLACE TABLE `project.dataset.unified_healthkit_adoption` AS

WITH

-- ────────────────────────────────────────────────────────────
-- CTE 1: App Store metadata — one row per app x healthkit_type
-- ────────────────────────────────────────────────────────────
app_store_normalized AS (
    SELECT
        'app_store'                                     AS source,
        app_id                                          AS source_id,
        app_name                                        AS name,
        TRIM(hk_type)                                   AS healthkit_type,
        category                                        AS category,
        PARSE_DATE('%Y-%m-%d', date_updated)            AS date,
        CAST(NULL AS STRING)                            AS sentiment,
        has_cycling_features                             AS has_cycling,
        review_count                                    AS popularity_metric
    FROM
        `project.dataset.app_store_metadata`,
        UNNEST(SPLIT(healthkit_types_mentioned, ';'))   AS hk_type
    WHERE
        TRIM(hk_type) != ''
),

-- ────────────────────────────────────────────────────────────
-- CTE 2: Developer Forum threads — one row per thread x type
-- ────────────────────────────────────────────────────────────
forum_normalized AS (
    SELECT
        'developer_forum'                               AS source,
        thread_id                                       AS source_id,
        title                                           AS name,
        TRIM(hk_type)                                   AS healthkit_type,
        category                                        AS category,
        PARSE_DATE('%Y-%m-%d', post_date)               AS date,
        sentiment                                       AS sentiment,
        is_wwdc23_related                               AS has_cycling,
        reply_count                                     AS popularity_metric
    FROM
        `project.dataset.developer_forum_threads`,
        UNNEST(SPLIT(healthkit_types_discussed, ';'))   AS hk_type
    WHERE
        TRIM(hk_type) != ''
),

-- ────────────────────────────────────────────────────────────
-- CTE 3: GitHub repos — one row per repo x healthkit_type
-- ────────────────────────────────────────────────────────────
github_normalized AS (
    SELECT
        'github'                                        AS source,
        repo_id                                         AS source_id,
        repo_name                                       AS name,
        TRIM(hk_type)                                   AS healthkit_type,
        language                                        AS category,
        PARSE_DATE('%Y-%m-%d', last_updated)            AS date,
        CAST(NULL AS STRING)                            AS sentiment,
        has_cycling_support                              AS has_cycling,
        stars                                           AS popularity_metric
    FROM
        `project.dataset.github_healthkit_repos`,
        UNNEST(SPLIT(healthkit_types_used, ';'))        AS hk_type
    WHERE
        TRIM(hk_type) != ''
)

-- ────────────────────────────────────────────────────────────
-- UNION ALL: Combine all three normalized sources
-- ────────────────────────────────────────────────────────────
SELECT * FROM app_store_normalized
UNION ALL
SELECT * FROM forum_normalized
UNION ALL
SELECT * FROM github_normalized;

-- ============================================================
-- VERIFICATION QUERIES
-- ============================================================

-- Verify row counts by source
SELECT
    source,
    COUNT(*) AS row_count,
    COUNT(DISTINCT source_id) AS unique_sources,
    COUNT(DISTINCT healthkit_type) AS unique_hk_types
FROM `project.dataset.unified_healthkit_adoption`
GROUP BY source
ORDER BY source;

-- Verify total unique HealthKit types
SELECT
    COUNT(DISTINCT healthkit_type) AS total_unique_types
FROM `project.dataset.unified_healthkit_adoption`;

-- Verify date range per source
SELECT
    source,
    MIN(date) AS earliest,
    MAX(date) AS latest
FROM `project.dataset.unified_healthkit_adoption`
GROUP BY source
ORDER BY source;

-- Verify WWDC23 cycling type counts
SELECT
    healthkit_type,
    source,
    COUNT(*) AS mention_count
FROM `project.dataset.unified_healthkit_adoption`
WHERE healthkit_type IN (
    'HKQuantityTypeCyclingSpeed',
    'HKQuantityTypeCyclingPower',
    'HKQuantityTypeCyclingCadence',
    'HKQuantityTypeCyclingFTP'
)
GROUP BY healthkit_type, source
ORDER BY healthkit_type, source;
