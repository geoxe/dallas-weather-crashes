# Dallas Weather vs. Traffic Accidents
Rain increases the Dallas accidents per hour by 50%, 
the largest jump occuring during the first rain after a three-day dry spell

An end-to-end data pipeline that combines ~7 years of Dallas traffic accident records
with hourly historical weather to measure how weather conditions affect crash frequency
and severity.

## Key findings

1. Wet weather showed a distinct increase in the rate of accidents 
2. Wet weather accidents were far more severe than dry weather ones.
3. Accidents were most common in temperatures below freezing and in temperatures above 95°F

![PowerBI Dashboard](docs/screenshots/Dashboard.png)

## Architecture

![Pipeline Architecture](docs/screenshots/architecture.png)

## Data sources
| Source | What | License |
|---|---|---|
| [US Accidents (2016–2023)](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents) — Moosavi et al. | Accident records from traffic APIs, Feb 2016 – Mar 2023 | CC BY-NC-SA 4.0 |
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | Hourly reanalysis weather for Dallas | CC BY 4.0 |

Citation: Moosavi, Sobhan, Mohammad Hossein Samavatian, Srinivasan Parthasarathy, and
Rajiv Ramnath. "A Countrywide Traffic Accident Dataset." 2019.

## Tech
Python (pandas, requests), DuckDB ,SQL ,Power BI , VS Code ,Git/GitHub

## Data quality
`src/load.py` checks for unmatched weather hours, missing values, and duplicate IDs, prints accidents per year to surface coverage changes.

## Limitations
- US Accidents comes from traffic-reporting APIs, not police reports, and coverage
  changes over time.
- Weather is from one point in Dallas and conditions vary across the city.
- Open-Meteo is modeled data, not an actual weather station.
- Daylight-savings cause an ambiguous hour to occur once a year.

## What I'd improve next
- Add TxDOT police crash data and compare it with the traffic-API data
- Scheduled updates with GitHub Actions
