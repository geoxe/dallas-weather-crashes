

import argparse #for cmd line functionality 
import glob #for finding files in directory w/o names 
import os #operating system module 
import pandas as pd #pandas functionality 

OUT_PATH = "data/processed/dallas_accidents.csv" #output file

#columns to keep in final dataset dallas_accidents.csv
KEEP_COLUMNS = [
    "ID", "Source", "Severity", "Start_Time", "End_Time",
    "Start_Lat", "Start_Lng", "Street", "City", "County", "State", "Zipcode",
    "Timezone", "Weather_Timestamp", "Temperature(F)", "Humidity(%)",
    "Visibility(mi)", "Wind_Speed(mph)", "Precipitation(in)",
    "Weather_Condition", "Sunrise_Sunset",
]


#Downloads the dataset, then caches it. Uses glob to find the CSV then uses a clear error if nothing is there.
def find_csv() -> str:
    """Download the dataset with kagglehub (cached after the first run)."""
    import kagglehub  # imported here so --csv works without it

    folder = kagglehub.dataset_download("sobhanmoosavi/us-accidents")
    files = glob.glob(os.path.join(folder, "*.csv"))
    if not files: #returns error message if file not found 
        raise FileNotFoundError(f"No CSV found in {folder}")
    return files[0]

#Reads the nationwide CSV, keeps only the rows pertaining to Dallas. Then joins the rows into one table at the end
#, this prevents the entire file from being loaded at once and keeps the relevant data. More memory efficent.
def extract_dallas(csv_path: str) -> pd.DataFrame: #function returns a panads table dataframe of Dallas data. 
    chunks = [] #empty list of Dallas data
    total = 0 #counter for number of rows 
    reader = pd.read_csv( #reader that runs through the dataset 
        csv_path,
        usecols=lambda c: c in KEEP_COLUMNS, #loading only the columns in the KEEP_COLUMNS list. Saves time
        chunksize=500_000, #500k rows at a time vs. the 7mil+ in the dataset
        low_memory=False,
        encoding="latin1", #how to read the text in the dataset
    )
    for i, chunk in enumerate(reader, start=1): #looping through all the chunks 
        total += len(chunk)
        dallas = chunk[(chunk["State"] == "TX") & (chunk["City"] == "Dallas")] #looks for rows only with Dallas, TX
        chunks.append(dallas) #adds a chunks Dallas rows to the list 
        print(f"  chunk {i}: scanned {total:,} rows, Dallas so far "#reading progress message
              f"{sum(len(c) for c in chunks):,}")
    return pd.concat(chunks, ignore_index=True) #combines all the Dallas, TX rows into one table. 

#Cleans the Dallas dataset; fixing text dates, broken dates, duplicate rows, and weird column names.
def clean(df: pd.DataFrame) -> pd.DataFrame: #cleans dataframe and returns a clean one. 
    before = len(df) #saving starting row count so it can be reported later.

    # Start_Time mixes formats (some have fractional seconds) -> format="mixed".
    # Times in this dataset are already local to the accident (US/Central for Dallas).
    # Has pandas work out each rows formats seperately vs assuming they're all the same. errors="coerce" turns any bad values into 'NaT' instead of crashing script.
    df["Start_Time"] = pd.to_datetime(df["Start_Time"], format="mixed", errors="coerce")  
    df["End_Time"] = pd.to_datetime(df["End_Time"], format="mixed", errors="coerce") 

    df = df.dropna(subset=["Start_Time"]) #drops any rows with empty times or rows with NaT
    df = df.drop_duplicates(subset="ID") #drops any rows with duplicate row IDs, keeps the first one

    #IMPORTANT LINE!!
    # key used to join to hourly weather
    df["accident_hour"] = df["Start_Time"].dt.floor("h") #rounds each time down to hour start, weather data only has one row per hour so each table has a matching value to join one


    # Friendlier column names for SQL
    #Start_Time	start_time
    #Temperature(F)	-> temperature_f
    #Humidity(%) ->	humidity_pct
    #Visibility(mi) ->	visibility_mi
    #Wind_Speed(mph) -> wind_speed_mph
    #Precipitation(in) -> precipitation_in
    df.columns = [
        c.lower().replace("(f)", "_f").replace("(%)", "_pct")
         .replace("(mi)", "_mi").replace("(mph)", "_mph").replace("(in)", "_in")
        for c in df.columns
    ]

    #Prints progress and shows how many rows are removed.
    print(f"Cleaning: {before:,} -> {len(df):,} rows "
          f"({before - len(df):,} dropped for bad times or duplicate IDs)")
    return df

#main method.
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", help="Path to an already-downloaded US Accidents CSV")
    args = parser.parse_args()

    csv_path = args.csv or find_csv() #Downlods file or finds cached copy and returns the path. 
    print(f"Reading {csv_path}") #Confirms what file is being read. 

    df = clean(extract_dallas(csv_path))  #extract Dallas, TX only rows and then runs clean function. Cleaned table is stored in 'df'

    #saves the cleaned dataset
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    df.to_csv(OUT_PATH, index=False)
    print(f"Saved {len(df):,} Dallas accidents to {OUT_PATH}") #print message
    print(f"Date range: {df['start_time'].min()} -> {df['start_time'].max()}") #print message


if __name__ == "__main__":
    main()
