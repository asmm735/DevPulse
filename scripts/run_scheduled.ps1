# Daily DevPulse run: ingest -> process -> alerts -> upload to S3. Logs to logs\scheduled_run.log
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force -Path logs | Out-Null
"==== $(Get-Date -Format s) start ====" | Out-File -Append -Encoding utf8 logs\scheduled_run.log
& .\venv\Scripts\python.exe -m src.pipeline --upload-s3 *>> logs\scheduled_run.log
$code = $LASTEXITCODE
"==== $(Get-Date -Format s) end (exit $code) ====" | Out-File -Append -Encoding utf8 logs\scheduled_run.log
exit $code
