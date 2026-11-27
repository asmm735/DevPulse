from datetime import date

import boto3
from moto import mock_aws

from src.pipeline import main
from src.storage.s3_manager import S3Manager, partition


def test_partition():
    assert partition(date(2026, 10, 6)) == "year=2026/month=10/day=06"


@mock_aws
def test_upload_raw_and_tables(tmp_path, monkeypatch):
    monkeypatch.delenv("AWS_PROFILE", raising=False)  # .env may set a profile that moto does not have
    from src import config

    main(["--sample", "--output", str(tmp_path)])
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket="devpulse-test")
    m = S3Manager("devpulse-test", client=s3)
    raw = m.upload_raw(config.SAMPLE_DIR, date(2026, 10, 6))
    proc = m.upload_tables(tmp_path, date(2026, 10, 6))
    assert "raw/github/acme_webapp/year=2026/month=10/day=06/issues.json" in raw
    assert "processed/issue_intelligence/year=2026/month=10/day=06/issue_intelligence.parquet" in proc
    assert len(proc) == 7 and len(s3.list_objects_v2(Bucket="devpulse-test")["Contents"]) == len(raw) + len(proc)
