-- ============================================================
-- ANALYTICS VIEWS
-- HealthKit Data Type Usage Analysis
-- Three views for dashboard consumption
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- VIEW 1: vw_healthkit_type_adoption
-- Adoption frequency by HealthKit data type across all sources
-- ────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW `project.dataset.vw_healthkit_type_adoption` AS
SELECT
    healthkit_type,

    -- Total mentions across all sources
    COUNT(*)                                            AS total_mentions,

    -- Mentions per source
    COUNTIF(source = 'app_store')                       AS app_store_mentions,
    COUNTIF(source = 'developer_forum')                 AS forum_mentions,
    COUNTIF(source = 'github')                          AS github_mentions,

    -- How many distinct sources mention this type
    COUNT(DISTINCT source)                              AS source_breadth,

    -- Distinct apps/threads/repos using this type
    COUNT(DISTINCT source_id)                           AS unique_adopters,

    -- Category spread: how many categories use this type
    COUNT(DISTINCT category)                            AS category_spread,

    -- Popularity-weighted score
    SUM(popularity_metric)                              AS weighted_popularity,

    -- Is this a WWDC23 cycling type?
    CASE
        WHEN healthkit_type IN (
            'HKQuantityTypeCyclingSpeed',
            'HKQuantityTypeCyclingPower',
            'HKQuantityTypeCyclingCadence',
            'HKQuantityTypeCyclingFTP'
        ) THEN TRUE
        ELSE FALSE
    END                                                 AS is_wwdc23_cycling_type,

    -- Adoption tier
    CASE
        WHEN COUNT(*) >= 50 THEN 'High'
        WHEN COUNT(*) >= 30 THEN 'Medium'
        ELSE 'Low'
    END                                                 AS adoption_tier

FROM `project.dataset.unified_healthkit_adoption`
GROUP BY healthkit_type
ORDER BY total_mentions DESC;


-- ────────────────────────────────────────────────────────────
-- VIEW 2: vw_sentiment_by_category
-- Sentiment analysis results by category and source
-- ────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW `project.dataset.vw_sentiment_by_category` AS
SELECT
    category,
    source,

    -- Total rows with sentiment data
    COUNT(*)                                            AS total_rows,
    COUNTIF(sentiment IS NOT NULL)                      AS rows_with_sentiment,

    -- Sentiment counts
    COUNTIF(sentiment = 'positive')                     AS positive_count,
    COUNTIF(sentiment = 'neutral')                      AS neutral_count,
    COUNTIF(sentiment = 'negative')                     AS negative_count,

    -- Sentiment percentages
    ROUND(
        SAFE_DIVIDE(
            COUNTIF(sentiment = 'positive'),
            COUNTIF(sentiment IS NOT NULL)
        ) * 100, 1
    )                                                   AS positive_pct,
    ROUND(
        SAFE_DIVIDE(
            COUNTIF(sentiment = 'neutral'),
            COUNTIF(sentiment IS NOT NULL)
        ) * 100, 1
    )                                                   AS neutral_pct,
    ROUND(
        SAFE_DIVIDE(
            COUNTIF(sentiment = 'negative'),
            COUNTIF(sentiment IS NOT NULL)
        ) * 100, 1
    )                                                   AS negative_pct,

    -- Net sentiment score: (positive - negative) / total
    ROUND(
        SAFE_DIVIDE(
            COUNTIF(sentiment = 'positive') - COUNTIF(sentiment = 'negative'),
            COUNTIF(sentiment IS NOT NULL)
        ) * 100, 1
    )                                                   AS net_sentiment_score,

    -- Average popularity metric for context
    ROUND(AVG(popularity_metric), 1)                    AS avg_popularity

FROM `project.dataset.unified_healthkit_adoption`
GROUP BY category, source
ORDER BY category, source;


-- ────────────────────────────────────────────────────────────
-- VIEW 3: vw_wwdc23_adoption_trends
-- Pre vs. post WWDC23 adoption of cycling types
-- WWDC23 date: 2023-06-05
-- ────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW `project.dataset.vw_wwdc23_adoption_trends` AS
WITH wwdc23_cutoff AS (
    SELECT DATE('2023-06-05') AS cutoff_date
),

all_types_with_period AS (
    SELECT
        u.*,
        CASE
            WHEN u.date < c.cutoff_date THEN 'pre_wwdc23'
            ELSE 'post_wwdc23'
        END AS period,
        CASE
            WHEN u.healthkit_type IN (
                'HKQuantityTypeCyclingSpeed',
                'HKQuantityTypeCyclingPower',
                'HKQuantityTypeCyclingCadence',
                'HKQuantityTypeCyclingFTP'
            ) THEN 'wwdc23_cycling'
            WHEN u.healthkit_type LIKE '%Cycling%' THEN 'legacy_cycling'
            ELSE 'non_cycling'
        END AS type_group
    FROM `project.dataset.unified_healthkit_adoption` u
    CROSS JOIN wwdc23_cutoff c
)

SELECT
    healthkit_type,
    type_group,
    period,
    source,

    -- Adoption counts
    COUNT(*)                                            AS mention_count,
    COUNT(DISTINCT source_id)                           AS unique_adopters,

    -- Category spread in this period
    COUNT(DISTINCT category)                            AS category_count,

    -- Average popularity
    ROUND(AVG(popularity_metric), 1)                    AS avg_popularity,

    -- Cycling flag correlation
    COUNTIF(has_cycling = TRUE)                         AS cycling_flagged_count,

    -- Sentiment (where available)
    COUNTIF(sentiment = 'positive')                     AS positive_sentiment,
    COUNTIF(sentiment = 'neutral')                      AS neutral_sentiment,
    COUNTIF(sentiment = 'negative')                     AS negative_sentiment

FROM all_types_with_period
GROUP BY healthkit_type, type_group, period, source
ORDER BY type_group, healthkit_type, period, source;
