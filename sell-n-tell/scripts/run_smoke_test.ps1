<#
.SYNOPSIS
    Automated one-click runner for Sell 'n Tell end-to-end smoke tests.

.DESCRIPTION
    Runs ws_smoke_test.py or ws_audio_smoke_test.py against the deployed GCP environment or local dev server.
    - Automatically loads configuration from .env (DEPLOYED_BASE_URL, DEPLOYED_STATIC_IP).
    - Automatically obtains Google Cloud identity token via gcloud personal SSO.
    - Handles IP DNS resolution and TLS SNI binding without disabling certificate verification.
    - Propagates exit codes accurately for CI/terminal runners.

.PARAMETER Scenario
    Optional scenario name: clean_save, correction, missing_topic, multi_topic, silence_nudge.
    Defaults to running all scenarios (or clean_save for -Audio).

.PARAMETER Local
    Run against local uvicorn server (http://localhost:8000) instead of deployed GCP.

.PARAMETER Raw
    Print full raw JSON events from the WebSocket stream.

.PARAMETER Audio
    Run real 16kHz audio streaming test (ws_audio_smoke_test.py).

.PARAMETER SaveAudio
    Save received model audio to a WAV file (only active when -Audio is specified).

.PARAMETER CheckHealth
    Probe /healthz endpoint before running WebSocket tests.

.PARAMETER Strict
    Treat discrepancies (e.g. silence watchdog) as test failures.

.EXAMPLE
    .\scripts\run_smoke_test.ps1
    .\scripts\run_smoke_test.ps1 -Audio
    .\scripts\run_smoke_test.ps1 -Scenario clean_save
    .\scripts\run_smoke_test.ps1 -Local
#>

[CmdletBinding()]
param (
    [string]$Scenario,
    [switch]$Local,
    [switch]$Raw,
    [switch]$Audio,
    [string]$SaveAudio,
    [switch]$CheckHealth,
    [switch]$Strict
)

$ErrorActionPreference = "Stop"

# 1. Resolve Python executable
$WorkspaceRoot = Split-Path -Parent $PSScriptRoot
$PyCandidates = @(
    (Join-Path $WorkspaceRoot "..\..\sell-n-tell\.venv\Scripts\python.exe"),
    (Join-Path $WorkspaceRoot "..\sell-n-tell\.venv\Scripts\python.exe"),
    (Join-Path $WorkspaceRoot ".venv\Scripts\python.exe"),
    (Join-Path $WorkspaceRoot "sell-n-tell\.venv\Scripts\python.exe")
)

$PythonExe = $null
foreach ($cand in $PyCandidates) {
    if (Test-Path $cand) {
        $PythonExe = (Resolve-Path $cand).Path
        break
    }
}

if (-not $PythonExe) {
    $uv = Get-Command uv -ErrorAction SilentlyContinue
    if ($uv) {
        $PythonExe = "uv"
        $UseUv = $true
    } else {
        $PythonExe = "python"
        $UseUv = $false
    }
} else {
    $UseUv = $false
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "       Sell 'n Tell End-to-End Smoke Test Runner            " -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Python Executable : $PythonExe" -ForegroundColor Gray
Write-Host "Working Directory : $WorkspaceRoot" -ForegroundColor Gray

# 2. Check health if requested (uses Python check_server_health to avoid curl -k and process token leakage)
if ($CheckHealth -and -not $Local) {
    Write-Host "`n[1/2] Verifying Load Balancer /healthz endpoint..." -ForegroundColor Yellow
    $HealthPy = "import os, sys; sys.path.insert(0, r'$PSScriptRoot'); from _deployed import check_server_health, load_env_file, get_sso_identity_token, normalize_endpoints, setup_dns_override, create_ssl_context; env = load_env_file(); url = os.environ.get('DEPLOYED_BASE_URL', 'https://dev-sellntell.agents.hdsupply.com'); ip = os.environ.get('DEPLOYED_STATIC_IP'); http_b, _ = normalize_endpoints(url); host = http_b.split('://')[1]; setup_dns_override(host, ip) if ip else None; tok = os.environ.get('DEPLOYED_AUTH_TOKEN') or get_sso_identity_token(); ok = check_server_health(http_b, token=tok, ssl_context=create_ssl_context()); sys.exit(0 if ok else 1)"
    if ($UseUv) {
        & uv run python -c $HealthPy
    } else {
        & $PythonExe -c $HealthPy
    }
    if ($LASTEXITCODE -eq 0) {
        Write-Host " -> Health check returned OK" -ForegroundColor Green
    } else {
        Write-Error "Health check failed (HTTP status not ok or endpoint unreachable)."
    }
}

# 3. Build script arguments
if ($Audio) {
    $ScriptPath = Join-Path $PSScriptRoot "ws_audio_smoke_test.py"
    Write-Host "Test Type         : Real Audio Streaming (16kHz PCM WAVs)" -ForegroundColor Magenta
} else {
    $ScriptPath = Join-Path $PSScriptRoot "ws_smoke_test.py"
    Write-Host "Test Type         : Text & Logic Protocol" -ForegroundColor Magenta
}

if ($UseUv) {
    $ArgsList = @("run", "python", $ScriptPath)
} else {
    $ArgsList = @($ScriptPath)
}

if ($Local) {
    $ArgsList += "--local"
    Write-Host "Mode              : Local Dev (http://localhost:8000)" -ForegroundColor Green
} else {
    Write-Host "Mode              : Deployed GCP (Dev Load Balancer)" -ForegroundColor Green
}

if ($Scenario) {
    $ArgsList += @("--scenario", $Scenario)
    Write-Host "Scenario          : $Scenario" -ForegroundColor Yellow
} else {
    if ($Audio) {
        Write-Host "Scenario          : clean_save (default)" -ForegroundColor Yellow
    } else {
        Write-Host "Scenario          : [All Scenarios]" -ForegroundColor Yellow
    }
}

if ($Raw) {
    $ArgsList += "--raw"
}
if ($Strict -and -not $Audio) {
    $ArgsList += "--strict"
}
if ($SaveAudio) {
    if (-not $Audio) {
        Write-Warning "-SaveAudio was passed without -Audio. Ignoring -SaveAudio."
    } else {
        $ArgsList += @("--save-audio", $SaveAudio)
    }
}

Write-Host "`nExecuting Smoke Test..." -ForegroundColor Cyan
if ($UseUv) {
    & uv @ArgsList
} else {
    & $PythonExe @ArgsList
}
exit $LASTEXITCODE
