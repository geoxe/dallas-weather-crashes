"""
Step 2: Download hourly historical weather for Dallas from Open-Meteo.

Free, no API key. Requests one year at a time to keep responses small,
saves each raw JSON response (so we can reprocess without re-downloading),
then combines everything into one hourly table.

Usage:
    python src/ingest_weather.py                          # 2016-01-01 .. 2023-03-31
    python src/ingest_weather.py --start 2020-01-01 --end 2020-12-31
"""
import argparse
import datetime as dt
import json
import os
import time

import pandas as pd
import requests

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
RAW_DIR = "data/raw/weather"
OUT_PATH = "data/processed/weather_hourly.csv"

DALLAS = {"latitude": 32.7767, "longitude": -96.7970}

HOURLY_VARS = [
    "temperature_2m", "relative_humidity_2m", "precipitation", "rain",
    "snowfall", "weather_code", "cloud_cover", "wind_speed_10m",
]


def year_ranges(start: dt.date, end: dt.date):
    """Split [start, end] into calendar-year pieces."""
    cur = start
    while cur <= end:
        year_end = min(dt.date(cur.year, 12, 31), end)
        yield cur, year_end
        cur = year_end + dt.timedelta(days=1)


def fetch(start: dt.date, end: dt.date, retries: int = 3) -> dict:
    params = {
        **DALLAS,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(HOURLY_VARS),
        "timezone": "America/Chicago",       # match the accident times (local)
        "temperature_unit": "fahrenheit",
        "precipitation_unit": "inch",
        "wind_speed_unit": "mph",
    }
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(ARCHIVE_URL, params=params, timeout=60)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            if attempt == retries:
                raise
            wait = 5 * attempt
            print(f"  request failed ({e}); retrying in {wait}s")
            time.sleep(wait)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2016-01-01")
    parser.add_argument("--end", default="2023-03-31")
    args = parser.parse_args()

    start = dt.date.fromisoformat(args.start)
    end = dt.date.fromisoformat(args.end)
    os.makedirs(RAW_DIR, exist_ok=True)

    frames = []
    for s, e in year_ranges(start, end):
        raw_path = os.path.join(RAW_DIR, f"weather_{s}_{e}.json")
        if os.path.exists(raw_path):
            print(f"{s} -> {e}: using cached {raw_path}")
            with open(raw_path) as f:
                data = json.load(f)
        else:
            print(f"{s} -> {e}: downloading")
            data = fetch(s, e)
            with open(raw_path, "w") as f:
                json.dump(data, f)
            time.sleep(1)  # be polite to the free API

        frames.append(pd.DataFrame(data["hourly"]))

    weather = pd.concat(frames, ignore_index=True)
    weather = weather.rename(columns={"time": "weather_hour"})
    weather["weather_hour"] = pd.to_datetime(weather["weather_hour"])
    weather = weather.drop_duplicates(subset="weather_hour")

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    weather.to_csv(OUT_PATH, index=False)
    print(f"Saved {len(weather):,} hourly rows to {OUT_PATH}")


if __name__ == "__main__":
    main()
