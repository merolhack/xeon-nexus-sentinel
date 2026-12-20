param(
    [int]$OllamaAgentPort = 8765,
    [int]$DshPort = 3080,
    [int]$DshHttpsPort = 8443,
    [switch]$Apply
)

$ErrorActionPreference = "Stop"

# Configures private Tailscale Serve (tailnet only, NEVER Funnel) for:
#   https://<magicdns-fqdn>        -> http://127.0.0.1:8765  (ollama-agent + LiteLLM + CBM + dsh jobs)
#   https://<magicdns-fqdn>:8443   -> http://127.0.0.1:3080  (dsh web UI)

$statusRaw = & tailscale status --json 2>&1
if ($LASTEXITCODE -ne 0 -or -not ($statusRaw -match '"BackendState"')) {
    Write-Output "[WARN] Tailscale no esta activo en Windows. Abre Tailscale y conectalo antes de ejecutar -Apply."
    Write-Output "Salida: $statusRaw"
    exit 2
}

$status = $statusRaw | ConvertFrom-Json
$backend = $status.BackendState
$dnsName = ($status.Self.DNSName).TrimEnd(".")

Write-Output "Tailscale BackendState: $backend"
Write-Output "MagicDNS FQDN:          $dnsName"
Write-Output "ollama-agent URL:       https://$dnsName"
Write-Output "dsh web URL:            https://${dnsName}:${DshHttpsPort}"

if ($backend -ne "Running") {
    Write-Output "[WARN] Tailscale esta en estado '$backend'. Conectalo y vuelve a ejecutar con -Apply."
    exit 2
}

if (-not $Apply) {
    Write-Output ""
    Write-Output "Modo simulacion (usa -Apply para activar Tailscale Serve):"
    Write-Output "  tailscale serve --bg --https=443 http://127.0.0.1:$OllamaAgentPort"
    Write-Output "  tailscale serve --bg --https=$DshHttpsPort http://127.0.0.1:$DshPort"
    Write-Output ""
    Write-Output "Para reiniciar dsh con la URL publica/VPN confiable (sin ?token= en dashboard):"
    Write-Output "  DSH_PROFILE=web-0.3-test ~/.dsh/scripts/start-dsh-clean.sh --no-open --public-url https://${dnsName}:${DshHttpsPort} --trusted-host ${dnsName}:${DshHttpsPort}"
    exit 0
}

tailscale serve --bg --https=443 "http://127.0.0.1:$OllamaAgentPort"
tailscale serve --bg --https=$DshHttpsPort "http://127.0.0.1:$DshPort"
tailscale serve status
