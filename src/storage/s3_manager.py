"""Upload raw JSON and processed Parquet to S3 using Hive-style date partitions.

    raw/github/<owner_repo>/year=YYYY/month=MM/day=DD/issues.json
    processed/<table>/year=YYYY/month=MM/day=DD/<table>.parquet
Credentials come from the normal AWS chain (`aws configure` or env vars)."""
from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import boto3

log = logging.getLogger(__name__)
TABLES = ["github_sentiment", "issue_intelligence", "repository_health", "daily_sentiment", "topic_trends",
          "alerts", "release_impact"]


def partition(run_date: date) -> str:
    return f"year={run_date:%Y}/month={run_date:%m}/day={run_date:%d}"


class S3Manager:
    def __init__(self, bucket, region=None, client=None):
        self.bucket = bucket
        self.s3 = client or boto3.client("s3", region_name=region)

    def upload_file(self, local, key):
        self.s3.upload_file(str(local), self.bucket, key)
        log.info("Uploaded s3://%s/%s", self.bucket, key)
        return key

    def upload_raw(self, raw_root, run_date):
        keys = []
        for repo_dir in sorted(Path(raw_root).glob("*")):
            for name in ("issues.json", "comments.json", "releases.json"):
                f = repo_dir / name
                if f.exists():
                    keys.append(self.upload_file(f, f"raw/github/{repo_dir.name}/{partition(run_date)}/{name}"))
        return keys

    def upload_tables(self, processed_dir, run_date):
        keys = []
        for t in TABLES:
            f = Path(processed_dir) / f"{t}.parquet"
            if f.exists():
                keys.append(self.upload_file(f, f"processed/{t}/{partition(run_date)}/{t}.parquet"))
        return keys
