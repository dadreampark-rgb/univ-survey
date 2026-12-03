<#
  대학 설문조사 자동화 프로그램 — Windows 서버 설치
  사용법 (관리자 PowerShell):
    powershell -ExecutionPolicy Bypass -File install.ps1
    powershell -ExecutionPolicy Bypass -File install.ps1 -InstallDir D:\UnivSurvey -Port 8080
  -NoService : 서비스 등록 없이 파일만 설치 (시험용)
#>
param(
  [string]$InstallDir = "C:\UnivSurvey",
  [int]$Port = 8080,
  [switch]$NoService
)
$ErrorActionPreference = "Stop"
$Pkg = Split-Path -Parent $MyInvocation.MyCommand.Path
function Say($m) { Write-Host "▶ $m" -ForegroundColor Cyan }

if (-not $NoService) {
  $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  if (-not $admin) { throw "관리자 권한으로 PowerShell을 실행한 뒤 다시 시도해 주세요." }
}

# 1. 파이썬 확인
Say "파이썬 확인"
$py = $null
foreach ($c in @("py -3.12", "py -3", "python")) {
  try {
    $v = & cmd /c "$c -c ""import sys;print(sys.version_info[0]*100+sys.version_info[1])""" 2>$null
    if ($LASTEXITCODE -eq 0 -and [int]$v -ge 310) { $py = $c; break }
  } catch {}
}
if (-not $py) {
  throw "Python 3.10 이상이 필요합니다. https://www.python.org 에서 설치하거나 'winget install Python.Python.3.12' 를 실행한 뒤 다시 시도해 주세요."
}
Say "사용할 파이썬: $py"

# 2. 버전 확인
$ver = (Select-String -Path "$Pkg\app\version.py" -Pattern 'VERSION\s*=\s*"([^"]+)"').Matches[0].Groups[1].Value
Say "설치 버전: $ver → $InstallDir"

# 3. 파일 복사
New-Item -ItemType Directory -Force "$InstallDir\versions\$ver", "$InstallDir\data" | Out-Null
Copy-Item "$Pkg\launcher.py" "$InstallDir\" -Force
Copy-Item "$Pkg\app" "$InstallDir\versions\$ver\" -Recurse -Force
Copy-Item "$Pkg\requirements.txt" "$InstallDir\" -Force

# 4. 실행 환경
Say "실행 환경 만들기 (처음 한 번, 1~3분)"
if (-not (Test-Path "$InstallDir\runtime\Scripts\python.exe")) {
  & cmd /c "$py -m venv ""$InstallDir\runtime"""
}
$rpy = "$InstallDir\runtime\Scripts\python.exe"
if (Test-Path "$Pkg\wheels") {
  & $rpy -m pip install --no-index --find-links "$Pkg\wheels" -r "$Pkg\requirements.txt" -q
} else {
  & $rpy -m pip install -r "$Pkg\requirements.txt" -q
}
if ($LASTEXITCODE -ne 0) { throw "필요한 구성요소 설치에 실패했습니다." }

# 5. 설정 파일
if (-not (Test-Path "$InstallDir\state.json")) {
  [IO.File]::WriteAllText("$InstallDir\state.json", '{"current": "' + $ver + '", "previous": null, "pending": null}')
}
$cfgPath = "$InstallDir\data\config.json"
if (-not (Test-Path $cfgPath)) {
  [IO.File]::WriteAllText($cfgPath, '{"host": "0.0.0.0", "port": ' + $Port + '}')
}

if ($NoService) { Say "파일 설치 완료 (서비스 등록 생략)"; exit 0 }

# 6. 방화벽
Say "방화벽 포트 $Port 열기"
if (-not (Get-NetFirewallRule -DisplayName "UnivSurvey $Port" -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName "UnivSurvey $Port" -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow | Out-Null
}

# 7. 서버가 켜지면 자동 실행 (작업 스케줄러, SYSTEM 계정)
Say "자동 실행 등록"
$action = New-ScheduledTaskAction -Execute $rpy -Argument "`"$InstallDir\launcher.py`"" -WorkingDirectory $InstallDir
$trigger = New-ScheduledTaskTrigger -AtStartup
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "UnivSurvey" -Action $action -Trigger $trigger -Settings $settings -User "SYSTEM" -RunLevel Highest -Force | Out-Null
Start-ScheduledTask -TaskName "UnivSurvey"

Start-Sleep -Seconds 6
try {
  $h = Invoke-RestMethod "http://127.0.0.1:$Port/healthz" -TimeoutSec 10
  Say "설치 완료: v$($h.version) 실행 중"
} catch {
  Write-Warning "프로그램 응답을 아직 받지 못했습니다. 잠시 뒤 확인하거나 $InstallDir\data\logs 폴더의 로그를 보세요."
}
Write-Host ""
Write-Host "브라우저에서 http://localhost:$Port/admin 에 접속해 최초 설정을 하세요." -ForegroundColor Green
Write-Host "학생이 학교 밖에서 접속하려면 학교 도메인과 HTTPS 설정이 필요합니다 (설치 안내서 4장)." -ForegroundColor Green
