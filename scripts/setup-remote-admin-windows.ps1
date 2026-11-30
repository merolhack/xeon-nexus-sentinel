[CmdletBinding()]
param(
    [switch]$Apply,
    [string]$PhoneTailscaleIp,
    [string]$SshUser
)

$ErrorActionPreference = 'Stop'
$logDirectory = Join-Path $env:LOCALAPPDATA 'Xeon-Nexus-Sentinel\logs'
$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$logFile = Join-Path $logDirectory "remote-admin-windows-$timestamp.log"
$script:results = @()
$script:exitCode = 0

function Write-Log {
    param(
        [Parameter(Mandatory = $true)][string]$Level,
        [Parameter(Mandatory = $true)][string]$Message
    )

    $line = '[{0}] [{1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Level, $Message
    Write-Host $line
    Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8
}

function Add-Result {
    param(
        [Parameter(Mandatory = $true)][string]$Status,
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$Detail
    )

    $script:results += [pscustomobject]@{
        Status = $Status
        Name   = $Name
        Detail = $Detail
    }
    Write-Log -Level $Status -Message "$Name - $Detail"
}

function Test-TailscaleIpv4 {
    param([string]$Address)

    $parsedAddress = $null
    if (-not [System.Net.IPAddress]::TryParse($Address, [ref]$parsedAddress)) {
        return $false
    }
    if ($parsedAddress.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
        return $false
    }

    $octets = $Address.Split('.')
    if ($octets.Count -ne 4 -or $parsedAddress.ToString() -ne $Address) {
        return $false
    }

    return ([int]$octets[0] -eq 100 -and [int]$octets[1] -ge 64 -and [int]$octets[1] -le 127)
}

function Test-TcpPort {
    param(
        [Parameter(Mandatory = $true)][string]$Address,
        [Parameter(Mandatory = $true)][int]$Port,
        [int]$TimeoutMilliseconds = 3000
    )

    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $pending = $client.BeginConnect($Address, $Port, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne($TimeoutMilliseconds, $false)) {
            return $false
        }
        $client.EndConnect($pending)
        return $true
    }
    catch {
        return $false
    }
    finally {
        $client.Close()
    }
}

try {
    New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
    New-Item -ItemType File -Path $logFile -Force | Out-Null
    Write-Log -Level INFO -Message 'Inicio de auditoría de acceso remoto Windows.'
    if ($Apply) {
        Write-Log -Level INFO -Message 'Modo APPLY: se configurarán el servicio sshd y una regla de firewall limitada al teléfono.'
    }
    else {
        Write-Log -Level INFO -Message 'Modo CHECK-ONLY: no se modificarán servicios ni firewall.'
    }

    $os = Get-CimInstance -ClassName Win32_OperatingSystem
    if ($os.Caption -match 'Windows 11') {
        Add-Result -Status PASS -Name 'Sistema operativo' -Detail $os.Caption
    }
    else {
        Add-Result -Status WARN -Name 'Sistema operativo' -Detail "Se esperaba Windows 11; detectado: $($os.Caption)"
    }

    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    $isAdministrator = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if ($isAdministrator) {
        Add-Result -Status PASS -Name 'Elevación' -Detail 'La sesión actual tiene privilegios de administrador.'
    }
    elseif ($Apply) {
        Add-Result -Status FAIL -Name 'Elevación' -Detail 'Ejecuta PowerShell como administrador para aplicar cambios.'
        throw 'Faltan privilegios de administrador.'
    }
    else {
        Add-Result -Status INFO -Name 'Elevación' -Detail 'La auditoría puede continuar sin elevación; APPLY sí requiere administrador.'
    }

    $capability = $null
    if (Get-Command Get-WindowsCapability -ErrorAction SilentlyContinue) {
        try {
            $capability = Get-WindowsCapability -Online -Name 'OpenSSH.Server~~~~0.0.1.0'
        }
        catch {
            Add-Result -Status WARN -Name 'OpenSSH Server capability' -Detail "No se pudo consultar la característica: $($_.Exception.Message)"
        }
    }
    else {
        Add-Result -Status WARN -Name 'OpenSSH Server capability' -Detail 'Get-WindowsCapability no está disponible en esta sesión.'
    }

    if ($capability -and $capability.State -eq 'Installed') {
        Add-Result -Status PASS -Name 'OpenSSH Server capability' -Detail 'La característica está instalada.'
    }
    elseif ($capability) {
        Add-Result -Status WARN -Name 'OpenSSH Server capability' -Detail 'No está instalada. Instálala desde Configuración > Sistema > Características opcionales; este script no descarga componentes.'
        if ($Apply) {
            throw 'OpenSSH Server no está instalado; no se aplicaron cambios.'
        }
    }

    $tailscaleService = Get-Service -Name 'Tailscale' -ErrorAction SilentlyContinue
    $tailscaleAddresses = @(
        Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object { Test-TailscaleIpv4 -Address $_.IPAddress } |
            Select-Object -ExpandProperty IPAddress -Unique
    )
    if ($tailscaleService -and $tailscaleService.Status -eq 'Running' -and $tailscaleAddresses.Count -gt 0) {
        Add-Result -Status PASS -Name 'Tailscale' -Detail "Servicio activo; IP(s) local(es): $($tailscaleAddresses -join ', ')."
    }
    else {
        Add-Result -Status WARN -Name 'Tailscale' -Detail 'Instala Tailscale desde su fuente oficial, inicia sesión y vuelve a ejecutar este script.'
        if ($Apply) {
            throw 'Tailscale no está activo o no tiene una IP de tailnet.'
        }
    }

    $sshdService = Get-Service -Name 'sshd' -ErrorAction SilentlyContinue
    if ($sshdService) {
        Add-Result -Status PASS -Name 'Servicio sshd' -Detail "Encontrado; estado actual: $($sshdService.Status)."
    }
    else {
        Add-Result -Status WARN -Name 'Servicio sshd' -Detail 'No se encontró el servicio. Verifica la instalación de OpenSSH Server.'
        if ($Apply) {
            throw 'El servicio sshd no está disponible.'
        }
    }

    if ($Apply) {
        if (-not (Test-TailscaleIpv4 -Address $PhoneTailscaleIp)) {
            Add-Result -Status FAIL -Name 'IP Tailscale del teléfono' -Detail 'Se requiere una IPv4 dentro del rango de Tailscale 100.64.0.0/10.'
            throw 'PhoneTailscaleIp es obligatorio y debe ser una IP Tailscale válida.'
        }
        if ([string]::IsNullOrWhiteSpace($SshUser)) {
            Add-Result -Status FAIL -Name 'Cuenta SSH' -Detail 'Se requiere -SshUser con una cuenta local estándar existente.'
            throw 'SshUser es obligatorio en modo APPLY.'
        }

        $localUser = Get-LocalUser -Name $SshUser -ErrorAction SilentlyContinue
        if (-not $localUser) {
            Add-Result -Status FAIL -Name 'Cuenta SSH' -Detail 'La cuenta local indicada no existe.'
            throw "La cuenta local '$SshUser' no existe."
        }
        $adminMembers = Get-LocalGroupMember -Group 'Administrators' -ErrorAction Stop
        $isUserAdmin = @($adminMembers | Where-Object { $_.SID.Value -eq $localUser.SID.Value }).Count -gt 0
        if ($isUserAdmin) {
            Add-Result -Status FAIL -Name 'Cuenta SSH' -Detail 'La cuenta indicada pertenece a Administrators; usa una cuenta estándar.'
            throw 'No se permite configurar SSH con una cuenta administradora.'
        }
        if (-not $localUser.Enabled -or -not $localUser.PasswordLastSet) {
            Add-Result -Status FAIL -Name 'Cuenta SSH' -Detail 'La cuenta debe estar habilitada y tener una contraseña configurada.'
            throw 'La cuenta SSH no está lista para autenticación.'
        }
        Add-Result -Status PASS -Name 'Cuenta SSH' -Detail 'Cuenta local habilitada y no administradora.'

        $sshdExecutable = Join-Path $env:SystemRoot 'System32\OpenSSH\sshd.exe'
        if (-not (Test-Path -LiteralPath $sshdExecutable)) {
            throw 'No se encontró sshd.exe aunque OpenSSH Server aparece instalado.'
        }
        & $sshdExecutable -t
        if ($LASTEXITCODE -ne 0) {
            throw 'sshd -t detectó un error de configuración; no se modificó el firewall.'
        }
        Add-Result -Status PASS -Name 'Configuración sshd' -Detail 'sshd -t terminó correctamente.'

        $ruleName = 'XeonNexus-OpenSSH-Tailscale-Phone'
        $existingScopedRule = Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
        if ($existingScopedRule) {
            Remove-NetFirewallRule -Name $ruleName
        }
        New-NetFirewallRule `
            -Name $ruleName `
            -DisplayName 'Xeon Nexus OpenSSH - Android Tailscale' `
            -Direction Inbound `
            -Action Allow `
            -Protocol TCP `
            -LocalPort 22 `
            -RemoteAddress $PhoneTailscaleIp `
            -Profile Any `
            -EdgeTraversalPolicy Block | Out-Null

        $defaultSshRule = Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -ErrorAction SilentlyContinue
        if ($defaultSshRule -and $defaultSshRule.Enabled -eq 'True') {
            Set-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -Enabled False
            Add-Result -Status PASS -Name 'Firewall OpenSSH predeterminado' -Detail 'Se deshabilitó la regla amplia predeterminada.'
        }
        Add-Result -Status PASS -Name 'Firewall Tailscale' -Detail "Regla TCP/22 limitada a $PhoneTailscaleIp."

        Set-Service -Name 'sshd' -StartupType Automatic
        Start-Service -Name 'sshd'
    }

    if (Test-TcpPort -Address '127.0.0.1' -Port 22) {
        Add-Result -Status PASS -Name 'Prueba TCP local' -Detail 'El puerto TCP/22 acepta conexiones en localhost.'
    }
    else {
        Add-Result -Status WARN -Name 'Prueba TCP local' -Detail 'No se pudo conectar a localhost:22; en CHECK-ONLY puede ser normal si sshd aún no está configurado.'
        if ($Apply) {
            throw 'El servicio SSH no quedó escuchando en el puerto TCP/22.'
        }
    }

    if ($Apply) {
        Add-Result -Status INFO -Name 'Prueba desde Android' -Detail 'Pendiente: desde Telcel 5G ejecuta ssh <usuario>@<IP-Tailscale-de-Windows> y confirma whoami y hostname.'
    }
    Add-Result -Status INFO -Name 'Alcance' -Detail 'La comprobación local no demuestra conectividad desde Telcel; no se abrieron puertos del router.'
}
catch {
    $script:exitCode = 1
    Add-Result -Status FAIL -Name 'Ejecución' -Detail $_.Exception.Message
}
finally {
    if (Test-Path -LiteralPath $logFile) {
        $passed = @($script:results | Where-Object Status -eq 'PASS').Count
        $warnings = @($script:results | Where-Object Status -eq 'WARN').Count
        $failed = @($script:results | Where-Object Status -eq 'FAIL').Count
        Write-Log -Level INFO -Message "Resumen: PASS=$passed WARN=$warnings FAIL=$failed; código de salida=$script:exitCode."
        Write-Log -Level INFO -Message "Log guardado en $logFile"
    }
}

exit $script:exitCode
