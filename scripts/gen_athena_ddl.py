"""python -m scripts.gen_athena_ddl <bucket>  ->  aws/athena/schema.sql (schemas read from data/processed/*.parquet)"""
import sys
from pathlib import Path

import pyarrow.parquet as pq

from src import config
from src.storage.s3_manager import TABLES

MAP = {"int64": "bigint", "int32": "int", "double": "double", "string": "string", "large_string": "string",
       "date32[day]": "date", "bool": "boolean"}
bucket = sys.argv[1] if len(sys.argv) > 1 else "YOUR_BUCKET"
out = ["CREATE DATABASE IF NOT EXISTS devpulse;\n"]
for t in TABLES:
    schema = pq.read_schema(config.PROCESSED_DIR / f"{t}.parquet")
    cols = ",\n  ".join(f"`{f.name}` {MAP.get(str(f.type), 'string')}" for f in schema)
    out.append(f"""CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.{t} (
  {cols}
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://{bucket}/processed/{t}/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://{bucket}/processed/{t}/year=${{year}}/month=${{month}}/day=${{day}}/'
);
""")
Path("aws/athena").mkdir(parents=True, exist_ok=True)
Path("aws/athena/schema.sql").write_text("\n".join(out), encoding="utf-8")
print("wrote aws/athena/schema.sql")
