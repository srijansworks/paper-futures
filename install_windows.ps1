# Run in PowerShell from this folder:  powershell -ExecutionPolicy Bypass -File .\install_windows.ps1 -Vault "C:\path\to\Obsidian Vault"
param([string]$Vault = "")
$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
if ($Vault) { Set-Content -Path (Join-Path $dir "vault.txt") -Value $Vault -Encoding UTF8 }
python -m pip install --user tzdata
if ($LASTEXITCODE) { throw "pip failed. Is Python 3.11+ installed and on PATH?" }
python (Join-Path $dir "test_bot.py")
if ($LASTEXITCODE) { throw "Tests failed. Not scheduling." }
$pyw = (Get-Command pythonw).Source
$action = New-ScheduledTaskAction -Execute $pyw -Argument "`"$dir\bot.py`" tick" -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "PaperFutures" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Scheduled every 5 minutes. Remove with: Unregister-ScheduledTask -TaskName PaperFutures"
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) { Write-Host "Claude Code not found: the code will make the daily pick on its own." }
