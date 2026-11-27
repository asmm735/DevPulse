"""Keep the pipeline's state (merged raw JSON + checkpoints) in S3 so a stateless Lambda can run incrementally.

    s3://<bucket>/state/raw/<owner_repo>/issues.json | comments.json | releases.json | repository.json
    s3://<bucket>/state/checkpoints/<owner_repo>_checkpoint.json
"""
from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)
PREFIX = "state/"


def pull_state(s3, bucket, raw_root, ckpt_dir):
    """Download state from S3 into the local folders. Returns the number of files restored."""
    n = 0
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=PREFIX):
        for obj in page.get("Contents", []):
            rel = obj["Key"][len(PREFIX):]
            if rel.startswith("raw/"):
                dest = Path(raw_root) / rel[len("raw/"):]
            elif rel.startswith("checkpoints/"):
                dest = Path(ckpt_dir) / rel[len("checkpoints/"):]
            else:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            s3.download_file(bucket, obj["Key"], str(dest))
            n += 1
    log.info("Restored %d state files from s3://%s/%s", n, bucket, PREFIX)
    return n


def push_state(s3, bucket, raw_root, ckpt_dir):
    """Upload the local state to S3. Returns the number of files written."""
    n = 0
    for f in sorted(Path(raw_root).rglob("*.json")):
        s3.upload_file(str(f), bucket, f"{PREFIX}raw/{f.relative_to(raw_root).as_posix()}")
        n += 1
    for f in sorted(Path(ckpt_dir).glob("*.json")):
        s3.upload_file(str(f), bucket, f"{PREFIX}checkpoints/{f.name}")
        n += 1
    log.info("Saved %d state files to s3://%s/%s", n, bucket, PREFIX)
    return n
