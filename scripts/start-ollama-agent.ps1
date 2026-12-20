param(
    [int]$Port = 8765,
    [string]$BindHost = "127.0.0.1",
    [string]$DshAllowedRepos = "xeon-nexus-sentinel,agent-orchestration-bench",
    [string]$LiteLlmUrl = "http://127.0.0.1:4000/v1",
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"

# Launcher for ollama-agent (loopback only, exposed privately via Tailscale Serve).
# Loads credentials from repository .env without printing secret values.

$RepoRoot = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $RepoRoot ".env"
$AgentDir = Join-Path $RepoRoot "ollama-agent"

if (-not (Test-Path $EnvFile)) {
    throw "No se encontro .env en $EnvFile"
}

$loadedNames = @()
Get-Content $EnvFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
        $parts = $line.Split("=", 2)
        $key = $parts[0].Trim()
        $val = $parts[1].Trim().Trim('"').Trim("'")
        if (-not [Environment]::GetEnvironmentVariable($key, "Process")) {
            [Environment]::SetEnvironmentVariable($key, $val, "Process")
            $loadedNames += $key
        }
    }
}

$env:LITELLM_BASE_URL = $LiteLlmUrl
$env:DSH_ALLOWED_REPOS = $DshAllowedRepos

$required = @("OLLAMA_AGENT_TOKEN", "OLLAMA_ALLOWED_MODELS", "DASHBOARD_ORIGINS")
$missing = @()
foreach ($r in $required) {
    if (-not [Environment]::GetEnvironmentVariable($r, "Process")) {
        $missing += $r
    }
}
if ($missing.Count -gt 0) {
    throw "Variables requeridas ausentes en .env: $($missing -join ', ')"
}

# Prefer local venv if available, otherwise system Python
$VenvPy = Join-Path $AgentDir ".venv\Scripts\python.exe"
$PythonExe = if (Test-Path $VenvPy) { $VenvPy } else { "python" }

Write-Output "ollama-agent config OK:"
Write-Output "  Bind:              http://${BindHost}:${Port}"
Write-Output "  LITELLM_BASE_URL:  $env:LITELLM_BASE_URL"
Write-Output "  LITELLM_MASTER_KEY: $(if ($env:LITELLM_MASTER_KEY) { '<SET>' } else { '<MISSING>' })"
Write-Output "  DSH_ALLOWED_REPOS: $env:DSH_ALLOWED_REPOS"
Write-Output "  OLLAMA_ALLOWED:    $env:OLLAMA_ALLOWED_MODELS"
Write-Output "  DASHBOARD_ORIGINS: $env:DASHBOARD_ORIGINS"
Write-Output "  PythonExe:         $PythonExe"

if ($CheckOnly) {
    & $PythonExe -c "import fastapi, uvicorn, httpx; print('Runtime deps: OK')"
    exit $LASTEXITCODE
}

Set-Location $AgentDir
& $PythonExe -m uvicorn app.main:create_app --factory --host $BindHost --port $Port
