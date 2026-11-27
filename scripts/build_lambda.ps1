# Builds dist\devpulse-lambda.zip (code + small dependencies; pandas/pyarrow come from the AWS layer).
# Run from the project folder:  .\scripts\build_lambda.ps1
$ErrorActionPreference = "Stop"
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
New-Item -ItemType Directory build, dist | Out-Null
python -m pip install --target build --platform manylinux2014_x86_64 --python-version 3.12 --only-binary=:all: `
    vaderSentiment python-dotenv pyyaml requests
Copy-Item -Recurse src build\src
Copy-Item -Recurse config build\config
Get-ChildItem build -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
Compress-Archive -Path build\* -DestinationPath dist\devpulse-lambda.zip -Force
Write-Host "Built dist\devpulse-lambda.zip"
