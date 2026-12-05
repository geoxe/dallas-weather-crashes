-- Rebuilt from the processed CSVs every time load.py runs.

CREATE OR REPLACE TABLE accidents AS
SELECT * FROM read_csv_auto('data/processed/dallas_accidents.csv');

CREATE OR REPLACE TABLE weather_hourly AS
SELECT
    *,
    precipitation >= 0.01 AS is_wet          -- at least 0.01 in of precipitation that hour
FROM read_csv_auto('data/processed/weather_hourly.csv');

-- One row per hour in the weather table, with how many accidents started that hour.
-- Hours with zero accidents are kept, which is what makes "accidents per hour"
-- comparisons fair.
CREATE OR REPLACE TABLE hourly_counts AS
SELECT
    w.*,
    HOUR(w.weather_hour)                  AS hour_of_day,
    DAYOFWEEK(w.weather_hour) IN (0, 6)   AS is_weekend,
    MONTH(w.weather_hour)                 AS month,
    YEAR(w.weather_hour)                  AS year,
    COUNT(a.id)                           AS accident_count
FROM weather_hourly w
LEFT JOIN accidents a ON a.accident_hour = w.weather_hour
GROUP BY ALL;

-- Each accident with the Open-Meteo weather for the hour it happened.
CREATE OR REPLACE VIEW accidents_with_weather AS
SELECT a.*, w.* EXCLUDE (weather_hour)
FROM accidents a
JOIN weather_hourly w ON a.accident_hour = w.weather_hour;
