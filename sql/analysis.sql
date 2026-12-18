-- Analysis queries. Run against data/dallas.duckdb after src/load.py.

-- Q1. Accidents per hour: wet vs dry hours (normalized, not raw totals)
SELECT
    CASE WHEN is_wet THEN 'wet' ELSE 'dry' END AS conditions, --if road is wet or dry
    COUNT(*)                                   AS hours, --count wet hours and dry hours
    SUM(accident_count)                        AS accidents, --total crashes in wet/dry conditions 
    ROUND(AVG(accident_count), 3)              AS accidents_per_hour --average crash per hour, round to 3 decimal places 
FROM hourly_counts --one row per hour 
GROUP BY 1; --one group per value (a wet row and a dry row)

-- Q2. Same comparison controlled for time of day
--     (rush hour drives counts, so compare wet vs dry at the SAME hour)
SELECT
    hour_of_day,
    ROUND(AVG(accident_count) FILTER (WHERE NOT is_wet), 3) AS dry_rate, --aggreggating dry rows for calculation
    ROUND(AVG(accident_count) FILTER (WHERE is_wet), 3)     AS wet_rate, --aggregating wet rows for calculation 
    ROUND(AVG(accident_count) FILTER (WHERE is_wet) 
        / NULLIF(AVG(accident_count) FILTER (WHERE NOT is_wet), 0), 2) AS wet_to_dry_ratio, --wet/dry ratio amount (division by 0 returns NULL instead of error)
    COUNT(*) FILTER (WHERE is_wet) AS wet_hours_sample --how many wet hours went into that row's wet rate
FROM hourly_counts
WHERE NOT is_weekend --not counting weekend driving patterns for more fair comparisons 
GROUP BY hour_of_day -- 24 groups by hour of day, 0-23 shown in order 
ORDER BY hour_of_day;

-- Q3. Testing if "first rain effect" results in more crashes or not 
WITH flagged AS ( --temp named result that exists only while the query runs. 
    SELECT
        *,
        -- dry hours in the previous 72 hours, assigns 0 to wet and 1 to dry. then sum to find the dry hours 
        SUM(CASE WHEN is_wet THEN 0 ELSE 1 END) OVER ( --sum as a window function, each hour gets its own total and no rows are collapsed.
            ORDER BY weather_hour ROWS BETWEEN 72 PRECEDING AND 1 PRECEDING --lines the hours up in time order. window frame, includes previous 72 rows 
        ) AS dry_hours_prev_72 --each hour now goes 0-72: how many of the previous 72 hours were dry.
    FROM hourly_counts
)
SELECT
    CASE --checks conditions top to bottom and stops at the first match 
        WHEN NOT is_wet                     THEN 'dry' --dry hours labeled first
        WHEN dry_hours_prev_72 = 72         THEN 'first rain after 3+ dry days' -- a wet hour whose prevuous 72 hours were all dry: first rain after a dry spell
        ELSE                                     'continuing rain' --any other wet hour
    END                            AS conditions,
    COUNT(*)                       AS hours,
    ROUND(AVG(accident_count), 3)  AS accidents_per_hour
FROM flagged
GROUP BY 1
ORDER BY accidents_per_hour DESC; --highest rate first 

-- Q4. Severity: are wet-weather accidents more severe? (severity 1 = minor .. 4 = major)
SELECT
    CASE WHEN is_wet THEN 'wet' ELSE 'dry' END AS conditions,
    COUNT(*)                                   AS accidents, --how many crashes happened in wet and dry conditions 
    ROUND(AVG(severity), 2)                    AS avg_severity, -- average severity on the dataset 1-4 scale 
    ROUND(100.0 * AVG(CASE WHEN severity >= 3 THEN 1 ELSE 0 END), 1) AS pct_severe  --gives a share of rows where condition is true and turns it into a percentage (ex: 3 1's and a 0 average to 0.75)
FROM accidents_with_weather --each accident with its hour's weather, including is_wet 
GROUP BY 1;

-- Q5. Temperature bands (Open-Meteo temperature, °F)
SELECT
    CASE --sorts each hour into 5 bands CASE stops at the first true condtion.
        WHEN temperature_2m < 32  THEN '1: below freezing' --labes start with numbers so ORDER BY sorts them coldest to hottest. 
        WHEN temperature_2m < 50  THEN '2: 32-49°F'
        WHEN temperature_2m < 75  THEN '3: 50-74°F'
        WHEN temperature_2m < 95  THEN '4: 75-94°F'
        ELSE                           '5: 95°F+'
    END                            AS temp_band,
    COUNT(*)                       AS hours, --how many hours in each band. 
    ROUND(AVG(accident_count), 3)  AS accidents_per_hour --crashes per hour in each band (rounded to 3 decimal places)
FROM hourly_counts
GROUP BY 1
ORDER BY 1;

-- Q6. Cross-check the two sources: does Kaggle's recorded weather condition
--     agree with Open-Meteo's precipitation for the same hour?
SELECT
    weather_condition, --kaggles text label, grouping column 
    COUNT(*)                                            AS accidents, --how many crashes had each label 
    ROUND(100.0 * AVG(CASE WHEN is_wet THEN 1 ELSE 0 END), 1) AS pct_open_meteo_says_wet --percentage of crashes open-meteo classified as wet 
FROM accidents_with_weather
WHERE weather_condition IS NOT NULL --skips crashes with no label (NULL)
GROUP BY 1
HAVING COUNT(*) >= 50 --keeps only labels with at least 50 crashes 
ORDER BY accidents DESC; --most common labels first 

-- Q7. Coverage check: accidents per month over time.
--     Big jumps usually mean the source data changed, not real-world crashes.
SELECT
    DATE_TRUNC('month', start_time) AS month, --cut each timestamp back to the start of its month, every crash in a month gets the same value so they can be grouped together 
    COUNT(*)                        AS accidents --crashes per month 
FROM accidents
GROUP BY 1 --one row per month
ORDER BY 1; --oldest first
