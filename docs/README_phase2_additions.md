<!-- Paste these two sections at the end of README.md -->

## Phase 2: automation, alerts and release analysis

- **Alerts** (`src/processing/alerts.py`): negative-sentiment spike (>= 30% relative rise week over week), high negativity (>= 50% negative), topic surge, and a backlog of open HIGH issues. Alerts are logged, written to the `alerts` table, shown on the dashboard (`/api/alerts`), and posted to `ALERT_WEBHOOK_URL` if set (Slack or Discord incoming webhook).
- **Release impact** (`src/ingestion/release_collector.py`, `release_impact` table): average sentiment and negative share in the 7 days before vs after each GitHub release, with a verdict (dropped / stable / improved). Only releases with both windows fully covered by data are scored.
- **Per-repository priority tier**: `issue_intelligence` now has `repo_percentile` and `attention_tier` (Top 5% / Top 10% / Normal within each repository).
- **Scheduled runs (Windows)**: `.\scripts\schedule_task.ps1` registers a daily 09:00 Task Scheduler job that runs `scripts\run_scheduled.ps1` (ingest, process, alerts, S3 upload) and logs to `logs\scheduled_run.log`. It only runs while the PC is on.
- After pulling this update, regenerate and re-run the Athena DDL (`python -m scripts.gen_athena_ddl <bucket>`) because there are two new tables and two new columns, then re-run `aws/athena/views.sql` for the new tables.

## Phase 2b: cloud automation (AWS Lambda + EventBridge)

`src/lambda_handler.py` runs the whole pipeline in Lambda on an EventBridge schedule. The function is stateless, so `src/storage/state_sync.py` restores the merged raw data and checkpoints from `s3://<bucket>/state/` at the start of each run and saves them back after a successful run. The GitHub token is read from SSM Parameter Store (SecureString). pandas and PyArrow come from the AWS SDK for pandas managed layer. Build the package with `.\scripts\build_lambda.ps1` and follow `aws/lambda/DEPLOY.md`.
