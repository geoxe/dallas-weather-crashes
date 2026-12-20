# Dallas Weather vs. Traffic Accidents
Rain increases the Dallas accidents per hour by 50%, 
the largest jump occuring during the first rain after a three-da dry spell

An end-to-end data pipeline that combines ~7 years of Dallas traffic accident records
with hourly historical weather to measure how weather conditions affect crash frequency
and severity.

## Key findings

1. Wet weather showed a distinct increase in the rate of accidents 
2. Wet weather accidents were far more severe than dry weather ones.
3. Accidents were most common in temperatures below freezing and in temperatures above 95°F

![Pipeline architecture](docs/screenshots/architecture.pngarchitecture.png)

## Architecture

```
Kaggle US Accidents (3 GB, US-wide)          Open-Meteo Historical API (hourly)
        │  chunked read, filter to Dallas            │  one request per year, raw JSON cached
        ▼                                            ▼
 data/processed/dallas_accidents.csv        data/processed/weather_hourly.csv
        └──────────────────┬─────────────────────────┘
                           ▼
                 DuckDB (data/dallas.duckdb)
          accidents · weather_hourly · hourly_counts
                           ▼
              SQL analysis  →  dashboard
```
*(Replace with a diagram image in `docs/architecture.png`.)*

## Data sources
| Source | What | License |
|---|---|---|
| [US Accidents (2016–2023)](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents) — Moosavi et al. | Accident records from traffic APIs, Feb 2016 – Mar 2023 | CC BY-NC-SA 4.0 |
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | Hourly reanalysis weather for Dallas | CC BY 4.0 |

Citation: Moosavi, Sobhan, Mohammad Hossein Samavatian, Srinivasan Parthasarathy, and
Rajiv Ramnath. "A Countrywide Traffic Accident Dataset." 2019.

## Tech stack
Python (pandas, requests) · DuckDB · SQL · Power BI (DAX) · VS Code · Git/GitHub

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate           # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt

python src/ingest_accidents.py   # downloads via Kaggle (see below), filters to Dallas
python src/ingest_weather.py     # downloads hourly weather 2016-01-01 .. 2023-03-31
python src/load.py               # builds data/dallas.duckdb and runs quality checks
python src/export_for_powerbi.py # writes Parquet files for the Power BI dashboard
```

The Power BI report (`dashboard/dallas_weather_crashes.pbix`) imports the Parquet files
from `data/powerbi/` via *Get Data → Parquet*.

**Kaggle access:** create a free Kaggle account, go to kaggle.com/settings/api → *Generate New Token*, and save the token as a file named `access_token` in `~/.kaggle/` (Windows: `C:\Users\<you>\.kaggle\`). The legacy option, *Create Legacy API Key*, downloads a kaggle.json instead:
and put the downloaded `kaggle.json` in `~/.kaggle/` (Windows: `C:\Users\<you>\.kaggle\`).
Never commit this file. Alternatively, download the CSV manually and run
`python src/ingest_accidents.py --csv path/to/US_Accidents_March23.csv`.

## Methodology
- **Join key:** each accident's start time is rounded down to the hour and matched to that hour's weather.
- **Normalization:** comparisons use *accidents per hour* of each condition, not raw totals
  (Dallas has far more dry hours than wet ones).
- **Controlling for time of day:** wet vs. dry is also compared within the same hour of day,
  so rush-hour traffic doesn't masquerade as a weather effect.
- **"Wet" hour:** ≥ 0.01 in of precipitation.

## Data quality
`src/load.py` checks for unmatched weather hours, missing values, and duplicate IDs,
and prints accidents per year to surface coverage changes.

Row counts
  accidents           130,303
  weather_hourly       63,528
  hourly_counts        63,528

Data quality checks
  [OK ] accidents with no matching weather hour: 0
  [OK ] weather hours with missing precipitation: 0
  [OK ] duplicate accident IDs: 0
  [OK ] accidents with missing severity: 0

Accidents per year (watch for coverage changes in the source data)
  2016: 11,873
  2017: 17,199
  2018: 14,200
  2019: 14,581
  2020: 17,703
  2021: 27,356
  2022: 24,150
  2023: 3,241

## Limitations
- US Accidents comes from traffic-reporting APIs, not police reports, and its coverage
  changes over time. Year-to-year differences may reflect the data source, not real-world trends.
- Weather is from one point in Dallas; conditions vary across the city.
- Open-Meteo is reanalysis (modeled) data, not a single weather station.
- Daylight-saving transitions create one ambiguous hour per year.

## What I'd improve next
- Add TxDOT CRIS police crash data and compare it with the traffic-API data
- Spatial analysis: which neighborhoods / highways see the largest rain effect
- Scheduled updates with GitHub Actions
