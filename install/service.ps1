# UnivSurvey service helper (called by the Setup .exe). ASCII only on purpose.
#   -Action install   : register auto-start task (SYSTEM), open firewall port, start, wait for /healthz
#   -Action stop      : stop task and the bundled python processes
#   -Action uninstall : stop, remove task and firewall rule (data folder is kept)
# Exit codes (install): 0 = ok, 2 = auto-start task failed but program started now, 3 = program did not start
# Log: <InstallDir>\data\logs\service.log
param(
  [Parameter(Mandatory = $true)][ValidateSet("install", "stop", "uninstall")][string]$Action,
  [Parameter(Mandatory = $true)][string]$InstallDir,
  [int]$Port = 8080
)
$ErrorActionPreference = "Continue"
$TaskName = "UnivSurvey"
$InstallDir = $InstallDir.TrimEnd('\')
$py = Join-Path $InstallDir "runtime\python.exe"
$launcher = Join-Path $InstallDir "launcher.py"
$logDir = Join-Path $InstallDir "data\logs"
New-Item -ItemType Directory -Force $logDir | Out-Null
$log = Join-Path $logDir "service.log"

function Log($m) { Add-Content -Path $log -Value ("[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $m) }

function Stop-Survey {
  Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
  $prefix = (Join-Path $InstallDir "runtime\").ToLower()
  Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {
    $_.ExecutablePath -and $_.ExecutablePath.ToLower().StartsWith($prefix)
  } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Seconds 1
}

function Remove-Rules {
  Get-NetFirewallRule -DisplayName "UnivSurvey*" -ErrorAction SilentlyContinue | Remove-NetFirewallRule -ErrorAction SilentlyContinue
  & netsh.exe advfirewall firewall delete rule name="UnivSurvey" | Out-Null
}

function Test-Task { & schtasks.exe /Query /TN $TaskName *> $null; return ($LASTEXITCODE -eq 0) }

function Wait-Healthy {
  for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Seconds 1
    try { Invoke-RestMethod "http://127.0.0.1:$Port/healthz" -TimeoutSec 2 | Out-Null; return $true } catch {}
  }
  return $false
}

function Register-Task {
  # 1st try: ScheduledTasks module
  try {
    $action = New-ScheduledTaskAction -Execute $py -Argument "`"$launcher`"" -WorkingDirectory $InstallDir
    $trigger = New-ScheduledTaskTrigger -AtStartup
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 `
      -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    $principal = New-ScheduledTaskPrincipal -UserId "NT AUTHORITY\SYSTEM" -LogonType ServiceAccount -RunLevel Highest
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
      -Principal $principal -Force -ErrorAction Stop | Out-Null
    Log "task registered (ScheduledTasks module)"
  } catch {
    Log "Register-ScheduledTask failed: $($_.Exception.Message)"
  }
  if (Test-Task) { return $true }
  # 2nd try: schtasks.exe
  $tr = "`"$py`" `"$launcher`""
  $out = & schtasks.exe /Create /F /TN $TaskName /SC ONSTART /RU SYSTEM /RL HIGHEST /TR $tr 2>&1
  Log "schtasks /Create: exit=$LASTEXITCODE $out"
  return (Test-Task)
}

Log "=== $Action (dir=$InstallDir port=$Port user=$env:USERNAME ps=$($PSVersionTable.PSVersion))"
switch ($Action) {
  "stop" { Stop-Survey }
  "uninstall" {
    Stop-Survey
    & schtasks.exe /Delete /F /TN $TaskName *> $null
    Remove-Rules
    Log "uninstalled task and firewall rule"
  }
  "install" {
    Stop-Survey
    Remove-Rules
    try {
      New-NetFirewallRule -DisplayName "UnivSurvey $Port" -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -ErrorAction Stop | Out-Null
      Log "firewall rule added"
    } catch {
      Log "New-NetFirewallRule failed: $($_.Exception.Message); trying netsh"
      & netsh.exe advfirewall firewall add rule name="UnivSurvey" dir=in action=allow protocol=TCP localport=$Port | Out-Null
    }

    $taskOk = Register-Task
    if ($taskOk) {
      & schtasks.exe /Run /TN $TaskName *> $null
      Log "task started"
      if (Wait-Healthy) { Log "healthy"; exit 0 }
      Log "task started but /healthz did not answer; see data\logs\launcher.log and server.log"
      exit 3
    }
    # Fallback: start now in the background so the admin page opens; auto-start may be missing.
    $env:PYTHONIOENCODING = "utf-8"
    Start-Process -FilePath $py -ArgumentList "`"$launcher`"" -WorkingDirectory $InstallDir -WindowStyle Hidden
    if (Wait-Healthy) {
      Log "started directly (auto-start task missing)"
      exit 2
    }
    Log "program did not start; see data\logs\launcher.log and server.log"
    exit 3
  }
}
exit 0
