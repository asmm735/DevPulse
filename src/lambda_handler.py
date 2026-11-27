"""AWS Lambda entry point.   Handler setting:  src.lambda_handler.handler

Each invocation: restore state from S3 -> incremental GitHub ingestion -> process -> upload tables to S3
-> save state back to S3. State is only saved after a fully successful run.

Environment variables:
  S3_BUCKET            required
  GITHUB_TOKEN_PARAM   SSM Parameter Store name of the (SecureString) GitHub token, e.g. /devpulse/github_token
  GITHUB_TOKEN         alternative to the parameter (plain env var, less safe)
  ALERT_WEBHOOK_URL    optional Slack/Discord webhook for alerts
Optional event keys: {"full": true} ignores checkpoints, {"max_issues": 200}.
"""
import os

os.environ.setdefault("DEVPULSE_BASE_DIR", "/tmp/devpulse")  # must be set before src.config is imported

import logging  # noqa: E402

import boto3  # noqa: E402

from src import config  # noqa: E402
from src.storage import state_sync  # noqa: E402

log = logging.getLogger("devpulse")


def _load_token():
    if os.getenv("GITHUB_TOKEN"):
        return
    param = os.getenv("GITHUB_TOKEN_PARAM")
    if not param:
        raise RuntimeError("Set GITHUB_TOKEN_PARAM (SSM parameter name) or GITHUB_TOKEN")
    resp = boto3.client("ssm").get_parameter(Name=param, WithDecryption=True)
    os.environ["GITHUB_TOKEN"] = resp["Parameter"]["Value"]


def handler(event, context):
    event = event or {}
    bucket = os.environ["S3_BUCKET"]
    s3 = boto3.client("s3")
    _load_token()

    from src import pipeline  # imported late so config paths are already set

    state_sync.pull_state(s3, bucket, config.RAW_DIR, config.CHECKPOINT_DIR)
    argv = ["--upload-s3"]
    if event.get("full"):
        argv.append("--full")
    if event.get("max_issues"):
        argv += ["--max-issues", str(int(event["max_issues"]))]
    tables = pipeline.main(argv)
    state_sync.push_state(s3, bucket, config.RAW_DIR, config.CHECKPOINT_DIR)

    result = {"status": "ok", "issues": int(len(tables["issue_intelligence"])),
              "records": int(len(tables["github_sentiment"])), "alerts": int(len(tables["alerts"]))}
    log.info("Run complete: %s", result)
    return result
