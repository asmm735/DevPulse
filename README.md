# DevPulse: GitHub Issue Intelligence & Developer Feedback Analytics

DevPulse collects GitHub issues and comments, measures developer sentiment with VADER, detects recurring problem areas, scores which issues need attention first, and reports repository health through Power BI and a web dashboard.

![DevPulse architecture](docs/architecture.png)

## What it answers

- What are developers unhappy about?
- Which repositories have the most negative feedback?
- Which problem areas (authentication, performance, installation, docs...) come up most?
- Which issues deserve attention first?

## Features

| Area | What is implemented |
|---|---|
| Ingestion | GitHub REST API client with pagination, retries, rate-limit back-off (`Retry-After` / `X-RateLimit-Reset`), and incremental loading via per-repository checkpoints |
| Cleaning | Strips code blocks, URLs, HTML and markdown; drops duplicates, bot comments, empty text, invalid timestamps and orphan comments (all logged) |
| Sentiment | VADER scores (positive, negative, neutral, compound) and a POSITIVE / NEUTRAL / NEGATIVE label for every issue and comment |
| Topics | Keyword-based detection over 11 categories plus "Other" (title matches weigh 3x) |
| Priority | Weighted score per issue, labelled LOW / MEDIUM / HIGH |
| Repository health | 0-100 score per repository from sentiment, resolution, priority and feedback sub-scores |
| Trends | Daily sentiment and weekly topic trends |
| Cloud analytics | Raw JSON and Parquet in S3 (date-partitioned), Athena tables over the Glue Data Catalog, latest-partition views |
| BI | 4-page Power BI dashboard on top of the Athena views |
| App | SQLite database, FastAPI backend (7 endpoints) and an HTML dashboard |
| Quality | 30 automated tests (`pytest`), logging to `logs/devpulse.log` |

## Tech stack

Python, pandas, requests, VADER, PyArrow, FastAPI, SQLite, Chart.js, pytest, boto3, AWS S3, AWS Athena, AWS Glue Data Catalog, Power BI.

## Scoring

**Priority score** (each component normalised to 0-1):

```
priority = 0.40 * sentiment      (only negativity counts)
         + 0.20 * engagement     (log-scaled comments + 2 * reactions)
         + 0.20 * issue type     (security > bug > unlabelled > enhancement/docs)
         + 0.10 * age            (open issues only, capped at 30 days)
         + 0.10 * discussion     (distinct commenters, capped at 10)

LOW <= 0.35 < MEDIUM <= 0.65 < HIGH
```

**Repository health** (0-100): 30% sentiment score + 25% resolution score + 25% priority score (1 - share of HIGH issues) + 20% feedback score (1 - share of negative records).

The score is on an absolute scale, so repositories can be compared fairly. A small repository with no large, highly negative issue can legitimately have zero HIGH issues.

Weights live in `src/processing/priority_engine.py` and `src/processing/transform.py`.

## Project structure

```
DevPulse/
├── config/repositories.yaml        repositories to track + lookback window
├── src/
│   ├── ingestion/                  GitHub client, issue and comment collectors
│   ├── processing/                 cleaner, sentiment, topics, priority, transform, analytics
│   ├── storage/                    local JSON/checkpoints, S3 uploader
│   ├── db/                         SQLite writer
│   ├── api/                        FastAPI app
│   └── pipeline.py                 command-line entry point
├── frontend/index.html             web dashboard
├── aws/athena/                     schema.sql, views.sql, analytics_queries.sql
├── scripts/                        sample-data and Athena DDL generators
├── data/sample/                    bundled fake data for offline demos and tests
├── dashboard/DevPulse.pbix         Power BI report
├── docs/                           architecture diagram and screenshots
└── tests/
```

## Setup (Windows / PowerShell)

```powershell
git clone https://github.com/asmm735/DevPulse.git
cd DevPulse
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env`:

```
GITHUB_TOKEN=<fine-grained token, read-only access to public repositories>
S3_BUCKET=<your bucket>        # only needed for --upload-s3
AWS_REGION=ap-south-1
```

## Run

```powershell
python -m pytest -q                              # 30 tests, no network needed
python -m src.pipeline --sample                  # offline demo on bundled data
python -m src.pipeline --max-issues 200          # small first run on real data
python -m src.pipeline                           # full run; later runs are incremental
python -m src.pipeline --full                    # ignore checkpoints
python -m src.pipeline --upload-s3               # also upload raw + processed data to S3
python -m uvicorn src.api.main:app --reload      # dashboard at http://127.0.0.1:8000, API docs at /docs
```

Add repositories in `config/repositories.yaml`. The first run fetches the last `lookback_days` (default 90); after that each run resumes from the checkpoint in `state/`. A run stopped early by `--max-issues` does not advance the checkpoint.

## Outputs

Written to `data/processed/` as CSV and Parquet, and loaded into `devpulse.db`:

| Table | Grain |
|---|---|
| `github_sentiment` | one row per issue or comment, with VADER scores |
| `issue_intelligence` | one row per issue: topic, average sentiment, priority score and level |
| `repository_health` | one row per repository |
| `daily_sentiment` | repository x day |
| `topic_trends` | repository x topic x week, with % change |

## API endpoints

`/api/health`, `/api/summary`, `/api/repositories`, `/api/issues`, `/api/topics`, `/api/sentiment/daily` (weekly buckets, last 90 days), `/api/trends/topics`. Most accept a `repository` filter.

## AWS and Power BI

1. Create an S3 bucket and an IAM user with S3 and Athena access, then run `aws configure`.
2. `python -m src.pipeline --upload-s3` uploads to `raw/github/<repo>/year=/month=/day=/` and `processed/<table>/year=/month=/day=/`.
3. `python -m scripts.gen_athena_ddl <bucket>` regenerates `aws/athena/schema.sql` from the real Parquet schemas. Run it in the Athena query editor (partition projection is used, so no `MSCK REPAIR` is needed).
4. Run `aws/athena/views.sql`. The `v_*` views keep only the latest upload, so re-running the pipeline never double counts.
5. In Power BI Desktop: Get data, Amazon Athena (Simba ODBC driver), Import mode, load the five `v_*` views, then open `dashboard/DevPulse.pbix`.

Dashboard pages: Executive Overview, Sentiment Analysis, Issue Intelligence, Repository Health.

## Screenshots

| | |
|---|---|
| ![Overview](docs/screenshots/overview.png) | ![Sentiment](docs/screenshots/sentiment.png) |
| ![Issue intelligence](docs/screenshots/issues.png) | ![Repository health](docs/screenshots/health.png) |

## Design notes and limitations

- The GitHub comments endpoint is repository-wide and includes pull-request comments. Comments that do not belong to a collected issue are counted as orphans and dropped, not scored.
- Topic detection is keyword-based on purpose, so VADER stays the visible core of the NLP. A TF-IDF or classifier layer is a natural next step.
- VADER is a general-purpose lexicon. Technical vocabulary and sarcasm can be mis-scored, so sentiment is a signal rather than ground truth.
- Priority and health weights are hand-chosen starting points, not fitted to labelled data.
- Not built yet: scheduled runs, alerting, Glue ETL jobs, and release-versus-sentiment correlation.

## Roadmap

- [ ] Scheduled ingestion (Windows Task Scheduler or AWS Lambda + EventBridge)
- [ ] Alerts on negative-sentiment spikes
- [ ] Per-repository priority percentile tier
- [ ] Release-vs-sentiment correlation
- [ ] Glue ETL job in place of the local processing step

## Phase 2: automation, alerts and release analysis

- **Alerts** (`src/processing/alerts.py`): negative-sentiment spike (>= 30% relative rise week over week), high negativity (>= 50% negative), topic surge, and a backlog of open HIGH issues. Alerts are logged, written to the `alerts` table, shown on the dashboard (`/api/alerts`), and posted to `ALERT_WEBHOOK_URL` if set (Slack or Discord incoming webhook).
- **Release impact** (`src/ingestion/release_collector.py`, `release_impact` table): average sentiment and negative share in the 7 days before vs after each GitHub release, with a verdict (dropped / stable / improved). Only releases with both windows fully covered by data are scored.
- **Per-repository priority tier**: `issue_intelligence` now has `repo_percentile` and `attention_tier` (Top 5% / Top 10% / Normal within each repository).
- **Scheduled runs (Windows)**: `.\scripts\schedule_task.ps1` registers a daily 09:00 Task Scheduler job that runs `scripts\run_scheduled.ps1` (ingest, process, alerts, S3 upload) and logs to `logs\scheduled_run.log`. It only runs while the PC is on.
- After pulling this update, regenerate and re-run the Athena DDL (`python -m scripts.gen_athena_ddl <bucket>`) because there are two new tables and two new columns, then re-run `aws/athena/views.sql` for the new tables.

## Phase 2b: cloud automation (AWS Lambda + EventBridge)

`src/lambda_handler.py` runs the whole pipeline in Lambda on an EventBridge schedule. The function is stateless, so `src/storage/state_sync.py` restores the merged raw data and checkpoints from `s3://<bucket>/state/` at the start of each run and saves them back after a successful run. The GitHub token is read from SSM Parameter Store (SecureString). pandas and PyArrow come from the AWS SDK for pandas managed layer. Build the package with `.\scripts\build_lambda.ps1` and follow `aws/lambda/DEPLOY.md`.
