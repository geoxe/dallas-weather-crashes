"""
Step 3: Load both cleaned datasets into DuckDB, build the joined tables,
and run data-quality checks.

Usage:
    python src/load.py
Then explore with:
    duckdb data/dallas.duckdb  (or run sql/analysis.sql from Python / DBeaver)
"""
import duckdb #duckdb viewer and explorer toosl

DB_PATH = "data/dallas.duckdb" #path for created database 

#main method 
def main(): 
    con = duckdb.connect(DB_PATH) #creates and connects to the dallas database. con is used to send SQL to the database. 

    with open("sql/schema.sql") as f: #reads the SQL file as one block of text
        con.execute(f.read()) #runs the SQL quiries in schema.sql 

    print("Row counts")
    for table in ["accidents", "weather_hourly", "hourly_counts"]:
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<16} {n:>10,}")

    print("\nData quality checks")
    checks = {
        "accidents with no matching weather hour":
            "SELECT COUNT(*) FROM accidents a "
            "LEFT JOIN weather_hourly w ON a.accident_hour = w.weather_hour "
            "WHERE w.weather_hour IS NULL",
        "weather hours with missing precipitation":
            "SELECT COUNT(*) FROM weather_hourly WHERE precipitation IS NULL",
        "duplicate accident IDs":
            "SELECT COUNT(*) - COUNT(DISTINCT id) FROM accidents",
        "accidents with missing severity":
            "SELECT COUNT(*) FROM accidents WHERE severity IS NULL",
    }
    for label, sql in checks.items():
        n = con.execute(sql).fetchone()[0]
        flag = "OK " if n == 0 else "WARN"
        print(f"  [{flag}] {label}: {n:,}")

    print("\nAccidents per year (watch for coverage changes in the source data)")
    for year, n in con.execute(
        "SELECT YEAR(start_time), COUNT(*) FROM accidents GROUP BY 1 ORDER BY 1"
    ).fetchall():
        print(f"  {year}: {n:,}")

    con.close()
    print(f"\nDatabase ready: {DB_PATH}")


if __name__ == "__main__":
    main()
