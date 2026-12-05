-- Analysis queries. Run against data/dallas.duckdb after src/load.py.

-- Q1. Accidents per hour: wet vs dry hours (normalized, not raw totals)
SELECT
    CASE WHEN is_wet THEN 'wet' ELSE 'dry' END AS conditions,
    COUNT(*)                                   AS hours,
    SUM(accident_count)                        AS accidents,
    ROUND(AVG(accident_count), 3)              AS accidents_per_hour
FROM hourly_counts
GROUP BY 1;

-- Q2. Same comparison controlled for time of day
--     (rush hour drives counts, so compare wet vs dry at the SAME hour)
SELECT
    hour_of_day,
    ROUND(AVG(accident_count) FILTER (WHERE NOT is_wet), 3) AS dry_rate,
    ROUND(AVG(accident_count) FILTER (WHERE is_wet), 3)     AS wet_rate,
    ROUND(AVG(accident_count) FILTER (WHERE is_wet)
        / NULLIF(AVG(accident_count) FILTER (WHERE NOT is_wet), 0), 2) AS wet_to_dry_ratio,
    COUNT(*) FILTER (WHERE is_wet) AS wet_hours_sample
FROM hourly_counts
WHERE NOT is_weekend
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- Q3. "First rain" effect: is the first wet hour after 3+ dry days worse
--     than rain that has been falling for a while?
WITH flagged AS (
    SELECT
        *,
        -- dry hours in the previous 72 hours
        SUM(CASE WHEN is_wet THEN 0 ELSE 1 END) OVER (
            ORDER BY weather_hour ROWS BETWEEN 72 PRECEDING AND 1 PRECEDING
        ) AS dry_hours_prev_72
    FROM hourly_counts
)
SELECT
    CASE
        WHEN NOT is_wet                     THEN 'dry'
        WHEN dry_hours_prev_72 = 72         THEN 'first rain after 3+ dry days'
        ELSE                                     'continuing rain'
    END                            AS conditions,
    COUNT(*)                       AS hours,
    ROUND(AVG(accident_count), 3)  AS accidents_per_hour
FROM flagged
GROUP BY 1
ORDER BY accidents_per_hour DESC;

-- Q4. Severity: are wet-weather accidents more severe? (severity 1 = minor .. 4 = major)
SELECT
    CASE WHEN is_wet THEN 'wet' ELSE 'dry' END AS conditions,
    COUNT(*)                                   AS accidents,
    ROUND(AVG(severity), 2)                    AS avg_severity,
    ROUND(100.0 * AVG(CASE WHEN severity >= 3 THEN 1 ELSE 0 END), 1) AS pct_severe
FROM accidents_with_weather
GROUP BY 1;

-- Q5. Temperature bands (Open-Meteo temperature, °F)
SELECT
    CASE
        WHEN temperature_2m < 32  THEN '1: below freezing'
        WHEN temperature_2m < 50  THEN '2: 32-49°F'
        WHEN temperature_2m < 75  THEN '3: 50-74°F'
        WHEN temperature_2m < 95  THEN '4: 75-94°F'
        ELSE                           '5: 95°F+'
    END                            AS temp_band,
    COUNT(*)                       AS hours,
    ROUND(AVG(accident_count), 3)  AS accidents_per_hour
FROM hourly_counts
GROUP BY 1
ORDER BY 1;

-- Q6. Cross-check the two sources: does Kaggle's recorded weather condition
--     agree with Open-Meteo's precipitation for the same hour?
SELECT
    weather_condition,
    COUNT(*)                                            AS accidents,
    ROUND(100.0 * AVG(CASE WHEN is_wet THEN 1 ELSE 0 END), 1) AS pct_open_meteo_says_wet
FROM accidents_with_weather
WHERE weather_condition IS NOT NULL
GROUP BY 1
HAVING COUNT(*) >= 50
ORDER BY accidents DESC;

-- Q7. Coverage check: accidents per month over time.
--     Big jumps usually mean the source data changed, not real-world crashes.
SELECT
    DATE_TRUNC('month', start_time) AS month,
    COUNT(*)                        AS accidents
FROM accidents
GROUP BY 1
ORDER BY 1;
