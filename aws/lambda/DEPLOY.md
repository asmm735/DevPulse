# Deploy DevPulse to AWS Lambda (EventBridge schedule)

Region: **ap-south-1 (Mumbai)**. Bucket: `devpulse-asmita-2026` (change in `iam_policy.json` if yours differs).
Every run: restore state from S3, fetch only new GitHub data, process, upload tables to S3, save state back.

## 0. Before you start (on your PC)
```powershell
python -m pytest -q
python -m src.pipeline --upload-s3            # makes sure local data/raw, state/ and the new tables exist
python -m scripts.seed_s3_state               # one-time: uploads current raw data + checkpoints to s3://<bucket>/state/
```
Without the seed step the first Lambda run re-fetches the last 90 days (works, but takes longer).
Use a rotated GitHub token, not the one that was shared earlier.

## 1. Store the GitHub token safely
Systems Manager -> Parameter Store -> Create parameter: name `/devpulse/github_token`, tier Standard, type **SecureString**, value = your token.

## 2. IAM role
IAM -> Roles -> Create role -> AWS service -> Lambda. Attach `AWSLambdaBasicExecutionRole`, name it `devpulse-lambda-role`.
Then Add permissions -> Create inline policy -> JSON -> paste `aws/lambda/iam_policy.json`.

## 3. Create the function
Lambda -> Create function -> Author from scratch: name `devpulse-pipeline`, runtime **Python 3.12**, architecture **x86_64**, existing role `devpulse-lambda-role`.

## 4. Upload the code
Code tab -> Upload from -> .zip file -> `devpulse-lambda.zip`.
Runtime settings -> Edit -> Handler: `src.lambda_handler.handler`.

## 5. Add the pandas layer
Layers -> Add a layer -> Specify an ARN:
`arn:aws:lambda:ap-south-1:336392948345:layer:AWSSDKPandas-Python312:27`
(If AWS says the version does not exist, take the current version number for ap-south-1 / Python312 / x86_64 from https://aws-sdk-pandas.readthedocs.io/en/stable/layers.html.)

## 6. Configuration
- General configuration: Memory **1024 MB**, Timeout **10 min**, Ephemeral storage 1024 MB.
- Environment variables:
  - `S3_BUCKET` = `devpulse-asmita-2026`
  - `GITHUB_TOKEN_PARAM` = `/devpulse/github_token`
  - `ALERT_WEBHOOK_URL` = (optional Slack/Discord webhook)
  - Do **not** set `AWS_PROFILE` or put keys in here.

## 7. Test
Test tab -> new event `{}` -> Test. Expect `{"status": "ok", "issues": ..., "records": ..., "alerts": ...}`.
Logs: CloudWatch -> Log groups -> `/aws/lambda/devpulse-pipeline`. Useful test events: `{"full": true}` (ignore checkpoints), `{"max_issues": 50}`.

## 8. Schedule it
Lambda -> Add trigger -> EventBridge (CloudWatch Events) -> Create a new rule: name `devpulse-schedule`, type Schedule expression, `rate(1 hour)`.
Start hourly, look at the run duration in CloudWatch, then tighten to `rate(15 minutes)` if you want.
If AWS allows it, set Configuration -> Concurrency -> Reserved concurrency = 1 so two runs never overlap.

## 9. Failure alarm (optional but good)
CloudWatch -> Alarms -> Create alarm -> Lambda -> Errors for `devpulse-pipeline`, Sum >= 1 over 1 hour, notify an SNS topic with your email.

## 10. Athena (new tables and columns)
```sql
DROP TABLE IF EXISTS devpulse.github_sentiment;
DROP TABLE IF EXISTS devpulse.issue_intelligence;
DROP TABLE IF EXISTS devpulse.repository_health;
DROP TABLE IF EXISTS devpulse.daily_sentiment;
DROP TABLE IF EXISTS devpulse.topic_trends;
```
Then: `python -m scripts.gen_athena_ddl devpulse-asmita-2026`, run `aws/athena/schema.sql`, then `aws/athena/views.sql` (7 views). Refresh Power BI.

## Housekeeping
- Delete the local scheduled task so runs do not double up: `schtasks /Delete /TN "DevPulse Daily" /F`.
- The cloud run now owns the checkpoints in `s3://<bucket>/state/`. If you run the pipeline locally against the same bucket, run `--sample` or expect your local state to diverge.
- Cost: this fits comfortably in the Lambda free tier, and your $5 budget alert is the safety net. To stop everything, disable the EventBridge rule.
- Rebuild the zip after code changes with `.\scripts\build_lambda.ps1` and upload it again.
