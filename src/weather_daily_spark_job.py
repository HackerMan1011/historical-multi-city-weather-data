import argparse
from pyspark.sql import functions as F
from pyspark.sql import SparkSession

def read_parquet(spark, path):
    """Return a DataFrame read from a Parquet file."""
    df = spark.read.parquet(path)
    return df

def table_name_constructor(catalog,schema,table):
    return f"{catalog}.{schema}.{table}"

def df_into_table(df,target_table,mode='overwrite'):
    """Write the dataframe into a delta table and returns nothing"""
    df.write.format("delta").mode(mode).saveAsTable(target_table)

def aggregation(df):
    """Performs aggregation on a dataframe and returns a daily aggregate dataframe"""
    aggregate=df.groupBy(F.col('city'),F.to_date('time').alias('date_key')).agg(
        F.round(F.avg(F.col('temperature_2m')),2).alias('average_temp'),
        F.max(F.col('temperature_2m')).alias('max_temp'),
        F.min(F.col('temperature_2m')).alias('min_temp'),
        F.round(F.sum(F.col('precipitation')),2).alias('total_precipitation'))
    return aggregate

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--catalog",required=True)
    parser.add_argument("--schema",required=True)
    parser.add_argument("--source_path",required=True)
    parser.add_argument("--raw_table",required=True)
    parser.add_argument("--daily_table",required=True)
    parser.add_argument("--mode",default="overwrite")
    args=parser.parse_args()
    spark=SparkSession.builder.getOrCreate()
    rt=table_name_constructor(catalog=args.catalog,schema=args.schema,table=args.raw_table)
    dt=table_name_constructor(catalog=args.catalog,schema=args.schema,table=args.daily_table)
    dat_frame=read_parquet(spark=spark,path=args.source_path)
    df_into_table(df=dat_frame,target_table=rt,mode=args.mode)
    daily_aggregate=aggregation(spark.table(rt))
    df_into_table(df=daily_aggregate,target_table=dt,mode=args.mode)

if __name__ == "__main__":
    main()