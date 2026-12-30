# Historical multi-city weather: pandas vs Spark

A small experiment that compares how pandas and Apache Spark (on Databricks) handle the same daily aggregation as the data grows. It is meant to show how each tool behaves at different sizes. It does not try to name a winner.

## The data

- Hourly weather for **15 cities** for all of **2025** (365 days × 24 hours), pulled from the free [Open-Meteo](https://open-meteo.com) archive API.
- Columns: temperature, apparent temperature, precipitation, rain and snowfall, plus the city name.
- Base size: **131,400 rows** (15 × 365 × 24).
- To simulate a bigger dataset, the base data is repeated **100 times**, with the copy number added to each city name (for example `Mumbai_0` to `Mumbai_99`). That gives **13,140,000 rows**.

## The workload

For every city and day, compute the average, maximum and minimum temperature and the total precipitation. The result has 5,475 rows for the base data and 547,500 rows for the 100x data.

## How it works

1. `src/large_open_meteo.py` downloads the data in one API call, saves the raw JSON, and converts it to Parquet (about 13 MB of JSON becomes under 1 MB of Parquet because Parquet is columnar and compressed).
2. `src/pandas_baseline.py` reads the Parquet file, builds the 100 copies, and times the `groupby` aggregation.
3. `src/weather_daily_spark_job.py` is a parameterised PySpark job that runs as a Databricks Job. It reads the Parquet file, saves it as a Delta table, then builds the daily aggregate table from that saved table.

## Results

Timings for the aggregation step only. Full notes are in [`docs/day65_results.md`](docs/day65_results.md).

| Rows | pandas | Spark |
|---|---|---|
| 131,400 | 0.057 s | 6.76 s first run, 0.76 s warm |
| 13,140,000 | about 1.3 to 1.7 s (varies between runs) | 2.74 s first run, 1.7 s warm |

- On the small data, pandas is much faster. Spark pays a fixed cost for planning and starting work on every query.
- On the large data, the two are about equal.
- The data grew 100 times. pandas took about 30 times longer, and Spark about 2.25 times longer. Spark's time grows more slowly, partly because it aggregates inside each partition before the shuffle.
- The Databricks job itself (two table writes) took 15 to 33 seconds on the base data. Most of that is startup and writing, not the aggregation.

## What this does and does not show

- The dataset is **not big enough** to show where Spark clearly wins. At 13 million rows pandas still fits in memory (whole-machine memory use rose from about 71% to 83% of a 16 GB laptop during the run) and finishes in seconds.
- The 100 copies are identical apart from the city name, so the data has no skew and compresses very well. Real data is messier.
- Spark was timed with a no-op write run twice, because Spark is lazy and the first run includes warm-up. The Spark time for the 13 million rows includes rebuilding the copies with a cross join, and that test ran in a Databricks notebook that is not included in this repo. The pandas time excludes loading and concatenating the copies.
- Single runs on one laptop and one serverless workspace. Treat the numbers as indications, not benchmarks.

## Project layout

```
.
├── README.md
├── .gitignore
├── src/
│   ├── large_open_meteo.py          # download, JSON to Parquet
│   ├── pandas_baseline.py           # pandas timing on 13.14M rows
│   └── weather_daily_spark_job.py   # Databricks job (PySpark)
├── docs/
│   └── day65_results.md             # detailed timings and takeaways
└── data/                            # generated, not committed
```

## How to run

Requirements: Python 3.11 (the version I tested with) with `requests`, `pandas` and `pyarrow`.

```bash
pip install -r requirements.txt

# 1. Download the data (writes JSON and Parquet into data/)
python src/large_open_meteo.py

# 2. Run the pandas baseline
python src/pandas_baseline.py
```

**Spark on Databricks (Free Edition, serverless):**

1. Upload `data/weather_15_cities_2025.parquet` to a Unity Catalog Volume.

2. Upload `src/weather_daily_spark_job.py` to your workspace.

    **Note** : The script shows 'Import "pyspark.sql" could not be resolved' warning as expected for PySpark when opened locally. This is not a bug in the script since it's a Pylance warning in VS Code, and PySpark comes with Databricks and isn't in requirements.txt.
    To silence it, please try installing pyspark using `pip` but the script can't be run locally as it reads from a Unity Catalog Volume and saves tables with `saveAsTable` into a catalog and schema, which exist only on Databricks.

3. Create a Job with a Python script task and these parameters (replace the placeholders):

```json
[
  "--catalog", "<catalog>",
  "--schema", "<schema>",
  "--source_path", "/Volumes/<catalog>/<schema>/<volume>/weather_15_cities_2025.parquet",
  "--raw_table", "<raw_table_name>",
  "--daily_table", "<daily_table_name>",
  "--mode", "overwrite"
]
```

The job overwrites its two output tables on every run, so a retry after a failure is safe.

## Tech stack

Python, pandas, PySpark, Delta Lake, Databricks (Jobs, serverless compute, Unity Catalog), Parquet.

## Data source

Weather data from [Open-Meteo.com](https://open-meteo.com), used under their free API terms, which require attribution.
