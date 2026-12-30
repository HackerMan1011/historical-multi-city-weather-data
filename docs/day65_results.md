# Day 65: pandas vs Spark (15 cities, hourly weather, 2025)

Date: 2026-12-29

## Aggregation timings (daily average, max, min temperature and total precipitation per city and day)

| Rows | Pandas groupby | Spark aggregation | Winner |
|---|---|---|---|
| 131,400 | 0.057 s | 6.76 s cold, 0.76 s warm | Pandas |
| 13,140,000 | 1.716 s | 2.74 s cold, 1.715 s warm | Tie |
| Growth for 100x data | about 30x | about 2.25x | Spark scales better |

Notes:
- Spark timed with `df.write.format("noop").mode("overwrite").save()`, run twice. The 13M figure includes rebuilding the data with a cross join (100 copies, city renamed `City_0` to `City_99`).
- The pandas figure excludes loading and concatenating. During the 13M-row pandas run, whole-machine memory use (Task Manager, not the process alone) rose from about 71% to 83% of 16 GB.

## Databricks job runs (weather_daily_spark_job.py, serverless, 131,400 rows)

| Run | Total | First write | Second write |
|---|---|---|---|
| Old code (re-reads the Parquet file), cold | 31.4 s | 11.4 s | 4.3 s |
| New code (reads the saved raw table), later run | 15.5 s | 2.8 s | 2.3 s |

Runs with the new code took 30 s, then 17 s and 17 s with identical code, so the speed-up is attributed to warm-up and caching, not the code change.

## Takeaways
1. Small data: pandas is faster. Spark pays a fixed cost per query.
2. Spark's time grows much more slowly with data, partly because of partial aggregation before the shuffle. It overtakes pandas beyond this size or when data no longer fits in memory.
3. Do not credit a code change without a fair test (repeat runs, same conditions).
4. AQE re-plans within one query using measured sizes. It does not learn from earlier runs.
5. Spark is lazy: time an action (a noop write), not a transformation, and run it twice.
