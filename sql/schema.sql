-- Creates a database from the cleaned CSV files for analysis. 

--Creates accidents table from the dallas_accidents.csv
CREATE OR REPLACE TABLE accidents AS
SELECT * FROM read_csv_auto('data/processed/dallas_accidents.csv');

-- Creates hourly weather table from weather_hourly 
CREATE OR REPLACE TABLE weather_hourly AS
SELECT
    *,
    precipitation >= 0.01 AS is_wet          -- creates new column in table, is_wet (boolean) when precip is at least 0.01 in that hour
FROM read_csv_auto('data/processed/weather_hourly.csv');

-- One row per hour in the weather table, with how many accidents started that hour.
-- Hours with zero accidents are kept, which is what makes "accidents per hour"
-- comparisons fair.
CREATE OR REPLACE TABLE hourly_counts AS
SELECT
    w.*, --keeps all weather columns
    HOUR(w.weather_hour)                  AS hour_of_day,
    DAYOFWEEK(w.weather_hour) IN (0, 6)   AS is_weekend,
    MONTH(w.weather_hour)                 AS month,
    YEAR(w.weather_hour)                  AS year, 
    COUNT(a.id)                           AS accident_count --counts crashes in each hour 
FROM weather_hourly w --starts from weather table 
LEFT JOIN accidents a ON a.accident_hour = w.weather_hour -- Joins accident to each hour, matches the accidents rounded down hour to the weather hour.
                                                        -- Hour with no accidents is kept with NULLs in the accident columns. 
GROUP BY ALL;
-- w. is a shortcut for for weather_hour

-- Each accident with the Open-Meteo weather for the hour it happened.
CREATE OR REPLACE VIEW accidents_with_weather AS
SELECT a.*, w.* EXCLUDE (weather_hour) --select both every accident column and every weather column except weather_hour 
FROM accidents a
JOIN weather_hourly w ON a.accident_hour = w.weather_hour; -- inner join, each accident gets the weather for its hour. 
