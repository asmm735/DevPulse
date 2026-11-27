import boto3
import pandas as pd
from moto import mock_aws

from src import config
from src.storage import state_sync


@mock_aws
def test_state_round_trip(tmp_path):
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket="devpulse-test")
    raw, ckpt = tmp_path / "raw", tmp_path / "state"
    (raw / "o_r").mkdir(parents=True)
    ckpt.mkdir()
    (raw / "o_r" / "issues.json").write_text('[{"issue_id": 1}]')
    (ckpt / "o_r_checkpoint.json").write_text('{"last_updated_at": "2026-10-01T00:00:00Z"}')
    assert state_sync.push_state(s3, "devpulse-test", raw, ckpt) == 2

    raw2, ckpt2 = tmp_path / "raw2", tmp_path / "state2"
    assert state_sync.pull_state(s3, "devpulse-test", raw2, ckpt2) == 2
    assert (raw2 / "o_r" / "issues.json").read_text() == '[{"issue_id": 1}]'
    assert (ckpt2 / "o_r_checkpoint.json").exists()


@mock_aws
def test_handler_pulls_runs_and_pushes_state(tmp_path, monkeypatch):
    import src.lambda_handler as lh
    from src import pipeline

    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(config, "CHECKPOINT_DIR", tmp_path / "state")
    monkeypatch.setenv("S3_BUCKET", "devpulse-test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setenv("GITHUB_TOKEN_PARAM", "/devpulse/github_token")
    boto3.client("ssm").put_parameter(Name="/devpulse/github_token", Value="tok", Type="SecureString")
    s3 = boto3.client("s3")
    s3.create_bucket(Bucket="devpulse-test")
    s3.put_object(Bucket="devpulse-test", Key="state/checkpoints/o_r_checkpoint.json", Body=b"{}")

    seen = {}

    def fake_main(argv):
        seen["argv"] = argv
        seen["restored"] = (config.CHECKPOINT_DIR / "o_r_checkpoint.json").exists()
        (config.RAW_DIR / "o_r").mkdir(parents=True, exist_ok=True)
        (config.RAW_DIR / "o_r" / "issues.json").write_text("[]")
        return {"issue_intelligence": pd.DataFrame({"a": [1, 2]}), "github_sentiment": pd.DataFrame({"a": [1]}),
                "alerts": pd.DataFrame()}

    monkeypatch.setattr(pipeline, "main", fake_main)
    out = lh.handler({"full": True, "max_issues": 50}, None)
    assert out == {"status": "ok", "issues": 2, "records": 1, "alerts": 0}
    assert seen["restored"] and seen["argv"] == ["--upload-s3", "--full", "--max-issues", "50"]
    import os
    assert os.environ["GITHUB_TOKEN"] == "tok"
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket="devpulse-test")["Contents"]]
    assert "state/raw/o_r/issues.json" in keys


def test_logging_has_no_file_handler_on_lambda(monkeypatch):
    import logging

    from src import pipeline

    monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "x")
    pipeline.setup_logging()
    assert not any(isinstance(h, logging.FileHandler) for h in logging.getLogger().handlers)
