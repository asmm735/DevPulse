# One-time setup. Run in PowerShell from the project folder:  .\scripts\schedule_task.ps1
$script = Join-Path $PSScriptRoot "run_scheduled.ps1"
schtasks /Create /F /SC DAILY /ST 09:00 /TN "DevPulse Daily" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File `"$script`""
Write-Host "Created. Test now with: schtasks /Run /TN `"DevPulse Daily`""
