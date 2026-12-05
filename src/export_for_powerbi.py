"""
Step 4: Export the analysis tables as Parquet files for Power BI.

Power BI Desktop has no built-in DuckDB connector, but it reads Parquet natively
(Get Data -> Parquet). Parquet keeps column types (dates, true/false, numbers),
so there is less cleanup in Power Query than with CSV.

Usage:
    python src/export_for_powerbi.py
Then in Power BI Desktop: Get Data -> Parquet -> choose each file in data/powerbi/
"""
import os

import duckdb

DB_PATH = "data/dallas.duckdb"
OUT_DIR = "data/powerbi"

# Label columns are computed here (in SQL) so Power BI can slice and chart them
# directly, without complex DAX.
HOURLY_SQL = """
SELECT
    * EXCLUDE (dry_hours_prev_72),
    CASE WHEN is_wet THEN 'Wet' ELSE 'Dry' END AS conditions,
    CASE
        WHEN NOT is_wet              THEN 'Dry'
        WHEN dry_hours_prev_72 = 72  THEN 'First rain after 3+ dry days'
        ELSE                              'Continuing rain'
    END AS rain_phase,
    CASE
        WHEN temperature_2m < 32 THEN '1: Below 32°F'
        WHEN temperature_2m < 50 THEN '2: 32-49°F'
        WHEN temperature_2m < 75 THEN '3: 50-74°F'
        WHEN temperature_2m < 95 THEN '4: 75-94°F'
        ELSE                          '5: 95°F+'
    END AS temp_band
FROM (
    SELECT
        *,
        SUM(CASE WHEN is_wet THEN 0 ELSE 1 END) OVER (
            ORDER BY weather_hour ROWS BETWEEN 72 PRECEDING AND 1 PRECEDING
        ) AS dry_hours_prev_72
    FROM hourly_counts
)
"""

ACCIDENTS_SQL = """
SELECT *, CASE WHEN is_wet THEN 'Wet' ELSE 'Dry' END AS conditions
FROM accidents_with_weather
"""

EXPORTS = {
    # one row per hour: weather + how many accidents started that hour
    "hourly_counts": HOURLY_SQL,
    # one row per accident, with the weather for its hour
    "accidents_with_weather": ACCIDENTS_SQL,
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    con = duckdb.connect(DB_PATH, read_only=True)

    for name, sql in EXPORTS.items():
        path = os.path.join(OUT_DIR, f"{name}.parquet").replace("\\", "/")
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")
        rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{path}')").fetchone()[0]
        size_mb = os.path.getsize(path) / 1_048_576
        print(f"  {name:<24} {rows:>10,} rows  {size_mb:6.1f} MB  -> {path}")

    con.close()
    print("\nDone. In Power BI Desktop: Get Data -> Parquet -> pick each file above.")


if __name__ == "__main__":
    main()
