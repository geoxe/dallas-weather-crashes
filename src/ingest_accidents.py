"""
Step 1: Extract Dallas accidents from the Kaggle US Accidents dataset.

The full CSV is ~3 GB (7.7M rows, whole US), so we read it in chunks and keep
only rows where State == "TX" and City == "Dallas".

Usage:
    python src/ingest_accidents.py                      # downloads via kagglehub
    python src/ingest_accidents.py --csv path/to/US_Accidents_March23.csv
"""
import argparse
import glob
import os

import pandas as pd

OUT_PATH = "data/processed/dallas_accidents.csv"

KEEP_COLUMNS = [
    "ID", "Source", "Severity", "Start_Time", "End_Time",
    "Start_Lat", "Start_Lng", "Street", "City", "County", "State", "Zipcode",
    "Timezone", "Weather_Timestamp", "Temperature(F)", "Humidity(%)",
    "Visibility(mi)", "Wind_Speed(mph)", "Precipitation(in)",
    "Weather_Condition", "Sunrise_Sunset",
]


def find_csv() -> str:
    """Download the dataset with kagglehub (cached after the first run)."""
    import kagglehub  # imported here so --csv works without it

    folder = kagglehub.dataset_download("sobhanmoosavi/us-accidents")
    files = glob.glob(os.path.join(folder, "*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV found in {folder}")
    return files[0]


def extract_dallas(csv_path: str) -> pd.DataFrame:
    chunks = []
    total = 0
    reader = pd.read_csv(
        csv_path,
        usecols=lambda c: c in KEEP_COLUMNS,
        chunksize=500_000,
        low_memory=False,
        encoding="latin1",
    )
    for i, chunk in enumerate(reader, start=1):
        total += len(chunk)
        dallas = chunk[(chunk["State"] == "TX") & (chunk["City"] == "Dallas")]
        chunks.append(dallas)
        print(f"  chunk {i}: scanned {total:,} rows, Dallas so far "
              f"{sum(len(c) for c in chunks):,}")
    return pd.concat(chunks, ignore_index=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)

    # Start_Time mixes formats (some have fractional seconds) -> format="mixed".
    # Times in this dataset are already local to the accident (US/Central for Dallas).
    df["Start_Time"] = pd.to_datetime(df["Start_Time"], format="mixed", errors="coerce")
    df["End_Time"] = pd.to_datetime(df["End_Time"], format="mixed", errors="coerce")

    df = df.dropna(subset=["Start_Time"])
    df = df.drop_duplicates(subset="ID")

    # Key used to join to hourly weather
    df["accident_hour"] = df["Start_Time"].dt.floor("h")

    # Friendlier column names for SQL
    df.columns = [
        c.lower().replace("(f)", "_f").replace("(%)", "_pct")
         .replace("(mi)", "_mi").replace("(mph)", "_mph").replace("(in)", "_in")
        for c in df.columns
    ]

    print(f"Cleaning: {before:,} -> {len(df):,} rows "
          f"({before - len(df):,} dropped for bad times or duplicate IDs)")
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", help="Path to an already-downloaded US Accidents CSV")
    args = parser.parse_args()

    csv_path = args.csv or find_csv()
    print(f"Reading {csv_path}")

    df = clean(extract_dallas(csv_path))

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    df.to_csv(OUT_PATH, index=False)
    print(f"Saved {len(df):,} Dallas accidents to {OUT_PATH}")
    print(f"Date range: {df['start_time'].min()} -> {df['start_time'].max()}")


if __name__ == "__main__":
    main()
