import pandas as pd
import time, os
from pathlib import Path

script_path = Path(__file__).resolve()
file_nm=os.path.join(script_path.parent.parent,"data","weather_15_cities_2025.parquet")
if not Path(file_nm).exists():
    raise FileNotFoundError(f"File not present : {file_nm}. Please run src/large_open_meteo.py first.")

# Read Parquet file and convert it into dataframe
raw_data=pd.read_parquet(file_nm)

# Extract date from time column and save it in a new column date_key
raw_data["date_key"]=raw_data["time"].dt.date

#Make 100 copies of the same data bu appending the counter to each city to simulate big data
items=[]
for i in range(100):
    copy=raw_data.copy()
    copy['city']=copy["city"]+'_'+str(i)
    items.append(copy)
big=pd.concat(items,ignore_index=True)
print(f"Raw Data Shape : {big.shape}")

#Start aggregation by city and date
start_time=time.perf_counter()
aggregate_df=big.groupby(['city','date_key']).agg(
    average_temp=("temperature_2m","mean"),
    max_temp=("temperature_2m","max"),
    min_temp=("temperature_2m","min"),
    total_precipitation=("precipitation","sum")).round({'average_temp':2,'total_precipitation':2})
end_time=time.perf_counter()

print(f"Time Taken : {end_time-start_time:.3f}")
print(f"Aggregate Data Shape : {aggregate_df.shape}")
print(aggregate_df.head(5))
