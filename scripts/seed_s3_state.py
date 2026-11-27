"""One-time: upload your existing local raw data + checkpoints to S3 so the Lambda continues incrementally
instead of re-fetching everything.     python -m scripts.seed_s3_state"""
import os

import boto3
from dotenv import load_dotenv

from src import config
from src.storage import state_sync

load_dotenv()
bucket = os.environ["S3_BUCKET"]
n = state_sync.push_state(boto3.client("s3"), bucket, config.RAW_DIR, config.CHECKPOINT_DIR)
print(f"Seeded {n} files to s3://{bucket}/state/")
