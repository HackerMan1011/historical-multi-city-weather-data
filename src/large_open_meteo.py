import requests, json, os
import pandas as pd
from pathlib import Path

script_path = Path(__file__).resolve()
data_path=os.path.join(script_path.parent.parent,"data")
os.makedirs(data_path,exist_ok=True)

api_url = "https://archive-api.open-meteo.com/v1/archive"
lats = [19.08, 28.61, 35.68, 12.97, 22.57, 34.15, 26.92, 25.57, 25.2, 1.35, 51.51, 64.15, -33.87, 40.71, -1.29]
lons = [72.88, 77.21, 139.69, 77.59, 88.36, 77.58, 70.91, 91.88, 55.27, 103.82, -0.13, -21.94, 151.21, -74.01, 36.82]
city=['Mumbai','Delhi','Tokyo','Bengaluru','Kolkata','Leh','Jaisalmer','Shillong','Dubai','Singapore','London','Reykjavik','Sydney','New York','Nairobi']


api_parameters = {
    "latitude": ",".join(str(x) for x in lats),
    "longitude": ",".join(str(x) for x in lons),
    "start_date": "2025-01-01",
    "end_date": "2025-12-31",
    "hourly": "temperature_2m,apparent_temperature,precipitation,rain,snowfall",
}

try:
    req = requests.get(url=api_url, params=api_parameters, timeout=30)
    req.raise_for_status()
    print(req.status_code)
except requests.exceptions.RequestException as e:
    print(f"Error : {e}")
    raise
else:
    req_data=req.json()

with open(os.path.join(data_path,"weather_15_cities_2025.json"), "w") as f:
    json.dump(req_data, f, indent=2)


with open(os.path.join(data_path,"weather_15_cities_2025.json"), "r") as f:
    data=json.load(f)

if len(data) != len(city):
    raise ValueError(f"Expected {len(city)} locations, got {len(data)}")

frames = []
for name, item in zip(city, data):
    df = pd.DataFrame(item["hourly"])
    df["city"] = name
    frames.append(df)

weather = pd.concat(frames, ignore_index=True)
weather["time"]=pd.to_datetime(weather["time"])
weather.to_parquet(os.path.join(data_path,"weather_15_cities_2025.parquet"),index=False)