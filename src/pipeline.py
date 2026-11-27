"""DevPulse pipeline.

    python -m src.pipeline --sample          # offline demo, no GitHub token needed
    python -m src.pipeline                   # real run: ingest -> VADER -> topics -> priority -> health
    python -m src.pipeline --full            # ignore checkpoints, re-fetch the lookback window
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import yaml
from dotenv import load_dotenv

from src import config
from src.ingestion.comment_collector import collect_comments
from src.ingestion.issue_collector import collect_issues
from src.ingestion.release_collector import collect_releases
from src.db.database import write_db
from src.processing.alerts import detect_alerts, send_webhook
from src.processing.analytics import daily_sentiment, release_impact, topic_trends
from src.processing.transform import (build_issue_intelligence, build_repository_health,
                                      build_sentiment_table)
from src.storage.local_store import checkpoint_path, load_json, save_json, upsert

load_dotenv()
log = logging.getLogger("devpulse")


def setup_logging():
    fmt = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    handlers = [logging.StreamHandler(sys.stdout)]
    if not os.getenv("AWS_LAMBDA_FUNCTION_NAME"):  # Lambda ships stdout to CloudWatch; its disk is read-only except /tmp
        config.LOG_DIR.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(config.LOG_DIR / "devpulse.log", encoding="utf-8"))
    logging.basicConfig(level=logging.INFO, format=fmt, handlers=handlers, force=True)


def ingest_repo(client, owner, repo, raw_root, ckpt_dir, lookback_days=90, full=False, max_issues=None):
    repository = f"{owner}/{repo}"
    repo_dir = Path(raw_root) / f"{owner}_{repo}"
    ckpt_file = checkpoint_path(ckpt_dir, repository)
    ckpt = load_json(ckpt_file, {})

    if full or not ckpt.get("last_updated_at"):
        since = (datetime.now(timezone.utc) - timedelta(days=lookback_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        log.info("%s: initial load since %s", repository, since)
    else:
        since = ckpt["last_updated_at"]
        log.info("%s: incremental load since %s", repository, since)

    save_json(repo_dir / "repository.json", client.get_repository(owner, repo))
    issues, truncated = collect_issues(client, owner, repo, since=since, max_issues=max_issues)
    comments = collect_comments(client, owner, repo, since=since)

    all_issues, n_new_i, n_upd_i = upsert(load_json(repo_dir / "issues.json", []), issues, "issue_id")
    all_comments, n_new_c, n_upd_c = upsert(load_json(repo_dir / "comments.json", []), comments, "comment_id")
    try:
        releases = collect_releases(client, owner, repo)
        all_rel, _, _ = upsert(load_json(repo_dir / "releases.json", []), releases, "release_id")
        save_json(repo_dir / "releases.json", all_rel)
    except Exception as exc:  # releases are optional; never fail the run for them
        log.warning("%s: could not fetch releases (%s)", repository, exc)
    save_json(repo_dir / "issues.json", all_issues)
    save_json(repo_dir / "comments.json", all_comments)

    if truncated:
        log.warning("%s: stopped at --max-issues, checkpoint NOT advanced", repository)
    else:
        stamps = [r["updated_at"] for r in issues + comments if r.get("updated_at")]
        if stamps:
            save_json(ckpt_file, {"repository": repository, "last_updated_at": max(stamps)})

    log.info("%s: issues new=%d updated=%d | comments new=%d updated=%d | status=SUCCESS",
             repository, n_new_i, n_upd_i, n_new_c, n_upd_c)


def load_raw(raw_root):
    issues, comments = [], []
    for repo_dir in sorted(Path(raw_root).glob("*")):
        issues += load_json(repo_dir / "issues.json", [])
        comments += load_json(repo_dir / "comments.json", [])
    return issues, comments


def load_releases(raw_root):
    out = []
    for repo_dir in sorted(Path(raw_root).glob("*")):
        out += load_json(repo_dir / "releases.json", [])
    return out


def save_table(df, out_dir, name):
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / f"{name}.csv", index=False)
    df.to_parquet(out_dir / f"{name}.parquet", index=False)


def process(raw_root, out_dir):
    issues, comments = load_raw(raw_root)
    log.info("Loaded %d issues and %d comments", len(issues), len(comments))
    if not issues:
        raise SystemExit("No raw issues found. Run ingestion first (or use --sample).")

    sentiment, _ = build_sentiment_table(issues, comments)
    intel = build_issue_intelligence(issues, sentiment)
    health = build_repository_health(intel, sentiment)
    tables = {
        "github_sentiment": sentiment,
        "issue_intelligence": intel,
        "repository_health": health,
        "daily_sentiment": daily_sentiment(sentiment),
        "topic_trends": topic_trends(intel),
        "alerts": detect_alerts(sentiment, intel),
        "release_impact": release_impact(sentiment, load_releases(raw_root)),
    }
    for a in tables["alerts"].itertuples():
        log.warning("ALERT [%s] %s %s: %s", a.severity, a.repository, a.alert_type, a.message)
    for name, df in tables.items():
        save_table(df, out_dir, name)
    write_db(tables, Path(out_dir) / "devpulse.db")
    log.info("Wrote %d tables + devpulse.db to %s", len(tables), out_dir)
    return tables


def print_summary(tables):
    intel, health = tables["issue_intelligence"], tables["repository_health"]
    print("\n=== Repository health ===")
    print(health[["repository", "total_issues", "avg_sentiment", "negative_percentage",
                  "high_priority_issues", "top_topic", "health_score"]].to_string(index=False))
    print("\n=== Top 10 priority issues ===")
    top = intel.sort_values("priority_score", ascending=False).head(10)
    print(top[["repository", "issue_number", "topic", "avg_sentiment", "comment_count",
               "priority_score", "priority_level"]].to_string(index=False))
    alerts = tables["alerts"]
    print("\n=== Alerts ===")
    print("\n".join(f"[{a.severity}] {a.repository}: {a.message}" for a in alerts.itertuples()) or "none")
    print("\n=== Issues by topic ===")
    print(intel.groupby("topic").agg(issues=("issue_id", "count"), avg_sentiment=("avg_sentiment", "mean"))
          .round(3).sort_values("issues", ascending=False).to_string())


def main(argv=None):
    p = argparse.ArgumentParser(description="DevPulse pipeline")
    p.add_argument("--sample", action="store_true", help="use bundled sample data (no token/network)")
    p.add_argument("--full", action="store_true", help="ignore checkpoints")
    p.add_argument("--max-issues", type=int, default=None)
    p.add_argument("--upload-s3", action="store_true", help="upload raw + processed data to S3 (needs S3_BUCKET)")
    p.add_argument("--config", default=str(config.CONFIG_PATH))
    p.add_argument("--output", default=str(config.PROCESSED_DIR))
    args = p.parse_args(argv)
    setup_logging()

    if args.sample:
        raw_root = config.SAMPLE_DIR
    else:
        from src.ingestion.github_client import GitHubClient

        cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
        client = GitHubClient()
        raw_root = config.RAW_DIR
        for r in cfg["repositories"]:
            ingest_repo(client, r["owner"], r["repo"], raw_root, config.CHECKPOINT_DIR,
                        cfg.get("lookback_days", 90), args.full, args.max_issues)

    tables = process(raw_root, Path(args.output))
    send_webhook(os.getenv("ALERT_WEBHOOK_URL"), tables["alerts"])
    if args.upload_s3:
        from src.storage.s3_manager import S3Manager

        bucket = os.getenv("S3_BUCKET")
        if not bucket:
            raise SystemExit("Set S3_BUCKET in .env to use --upload-s3")
        s3, today = S3Manager(bucket, os.getenv("AWS_REGION")), datetime.now(timezone.utc).date()
        if not args.sample:
            s3.upload_raw(raw_root, today)
        s3.upload_tables(Path(args.output), today)
    print_summary(tables)
    return tables


if __name__ == "__main__":
    main()
