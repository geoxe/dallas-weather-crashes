"""
Step 2: Download hourly historical weather for Dallas from Open-Meteo.

Free, no API key. Requests one year at a time to keep responses small,
saves each raw JSON response (so we can reprocess without re-downloading),
then combines everything into one hourly table.

Usage:
    python src/ingest_weather.py                          # 2016-01-01 .. 2023-03-31
    python src/ingest_weather.py --start 2020-01-01 --end 2020-12-31
"""
import argparse #for entering cmd line options 
import datetime as dt #for working with dates and times
import json #for reading and writng json files
import os #os functionality 
import time #time tools 

import pandas as pd #for turning JSON lists into a table 
import requests #for calling the Open-Metoeo API

#constants 
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive" #for getting data from Open-Meteo
RAW_DIR = "data/raw/weather" #untouched data from the API gets saved here, cache
OUT_PATH = "data/processed/weather_hourly.csv" #final cleaned file gets saved here and then 

DALLAS = {"latitude": 32.7767, "longitude": -96.7970} #Dictionary for API parameters 

HOURLY_VARS = [ #list of measurements to request for every hour 
    "temperature_2m", "relative_humidity_2m", "precipitation", "rain",
    "snowfall", "weather_code", "cloud_cover", "wind_speed_10m",
]

#breaks down the date range into one year per JSON file, smaller requests for speed, readable progress and better caching.
def year_ranges(start: dt.date, end: dt.date): 
    """Split [start, end] into calendar-year pieces."""
    cur = start #start date
    while cur <= end: #while current date is less than year date
        year_end = min(dt.date(cur.year, 12, 31), end) #where current year stops 
        yield cur, year_end #return a pair of dates
        cur = year_end + dt.timedelta(days=1) #moving to the next date

#pulls a piece of weather data from open-metoero and returns a response. If request fails it will wait and then try again up to 3 times anda then give up
def fetch(start: dt.date, end: dt.date, retries: int = 3) -> dict: #start and end dates for a request, retries and returns a dictionary (JSON response)
    params = { #the API request parameters
        **DALLAS, #requesting dallas only using lat,long coordinates from the constant
        "start_date": start.isoformat(), #converts the data objest into text format the API accepts
        "end_date": end.isoformat(), #converts the data objest into text format the API accepts
        "hourly": ",".join(HOURLY_VARS), #says which measurements to return joined with commas
        "timezone": "America/Chicago", # IMPORTANT!! match the accident times (local), would crash w/o bc API returns UTC times. Every crash would be matched to the wrong part of the day 
        "temperature_unit": "fahrenheit", #matching accident data units for readability
        "precipitation_unit": "inch",  #matching accident data units for readability
        "wind_speed_unit": "mph",  #matching accident data units for readability
    }
    for attempt in range(1, retries + 1): #retry loop
        try: #try/except case for attempting request 
            r = requests.get(ARCHIVE_URL, params=params, timeout=60) #attempting a request
            r.raise_for_status() #check response status code 
            return r.json() #converts the JSON text into a Python disctionary and returns.
        except requests.RequestException as e: 
            if attempt == retries:
                raise
            wait = 5 * attempt #extending wait time per attempt as a backoff
            print(f"  request failed ({e}); retrying in {wait}s") #request failed print 
            time.sleep(wait)

#main method 
def main():
    #parser arguments for cmd line
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2016-01-01")
    parser.add_argument("--end", default="2023-03-31")
    args = parser.parse_args()

    #converts command line options from text into real dates. Also checks input and stops scripts 
    start = dt.date.fromisoformat(args.start) 
    end = dt.date.fromisoformat(args.end)
    os.makedirs(RAW_DIR, exist_ok=True) #creates data/raw/weather directory 

    frames = [] #empty list that will collect one table per year 
    for s, e in year_ranges(start, end): #hands out yearly pieces and unpacks each into (s)tart and (e)nd
        raw_path = os.path.join(RAW_DIR, f"weather_{s}_{e}.json") #names the JSON file based on the date range
        if os.path.exists(raw_path): #if a file already exists reads it instead of downloading 
            print(f"{s} -> {e}: using cached {raw_path}") 
            with open(raw_path) as f: #opens the file and closes it when finished 
                data = json.load(f) #reads json and returns it as a dictionary 
        else:
            print(f"{s} -> {e}: downloading") #downloads the year and retries if needed
            data = fetch(s, e) 
            with open(raw_path, "w") as f: #opens file for writing 
                json.dump(data, f) #saves responses as a json 
            time.sleep(1)  # being polite to the free API;waiting 1s before next request 

        frames.append(pd.DataFrame(data["hourly"])) #converting each year into its own table 

    weather = pd.concat(frames, ignore_index=True) #stacks all the yearly tables into one from top to bottom and renumbers the rows from 0
    weather = weather.rename(columns={"time": "weather_hour"}) #renames the APIs time column to weather_hour 
    weather["weather_hour"] = pd.to_datetime(weather["weather_hour"]) #converts text times into real date-times 
    weather = weather.drop_duplicates(subset="weather_hour") #drops duplicate weather hours

    #saving the newly created .csv table 
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    weather.to_csv(OUT_PATH, index=False)
    print(f"Saved {len(weather):,} hourly rows to {OUT_PATH}")


if __name__ == "__main__":
    main()
