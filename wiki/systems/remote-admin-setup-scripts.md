---
type: system
title: "Scripts de preparación de acceso remoto para Windows y AlmaLinux"
description: "Auditoría y configuración explícita de Tailscale más OpenSSH para administrar la laptop y el HP ProLiant desde Android, con logs y firewall restringido"
tags: [remote-admin, tailscale, openssh, windows-11, almalinux-9, firewall, android]
created: 2026-11-30
updated: 2026-11-30
---

# Scripts de preparación de acceso remoto para Windows y AlmaLinux

## Alcance y límites

Estos scripts preparan el acceso de terminal por Tailscale y OpenSSH; no convierten el dashboard ni Cloud Relay en un plano de control, no ejecutan prompts, no instalan un agente de shell y no abren puertos en el router. Ambos funcionan en modo de solo lectura por defecto. El modo `--apply` o `-Apply` cambia servicios y firewall, y requiere datos explícitos del teléfono.

No se descargan paquetes automáticamente. Primero instala Tailscale desde su fuente oficial en Android, Windows y AlmaLinux, inicia sesión en la misma tailnet y verifica la identidad de cada dispositivo. En Windows, instala OpenSSH Server desde Características opcionales si aún no está presente. En el teléfono, conserva la clave privada en el almacén seguro del cliente SSH; no la copies al repositorio ni a logs.

Usa una cuenta SSH estándar ya existente, no `root` ni una cuenta administradora. Antes del viaje, configura y prueba autenticación por clave pública. El firewall no sustituye las ACL de Tailscale ni la autenticación SSH.

## Windows 11

Script: [`scripts/setup-remote-admin-windows.ps1`](../../scripts/setup-remote-admin-windows.ps1).

Abre PowerShell como administrador desde la raíz del repositorio. La auditoría inicial no cambia servicios ni firewall:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-remote-admin-windows.ps1
```

`-ExecutionPolicy Bypass` aplica solo al proceso lanzado; no cambia la política global del equipo. Consulta la IP Tailscale del Android en la aplicación. Después, ejecuta el modo de aplicación indicando esa IP y el nombre de una cuenta local estándar existente:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-remote-admin-windows.ps1 -Apply -PhoneTailscaleIp 100.x.x.x -SshUser usuario-estandar
```

El script comprueba Windows, OpenSSH Server, Tailscale, la cuenta local y el puerto TCP/22. En modo de aplicación habilita `sshd` al inicio, crea una regla TCP/22 limitada a la IP Tailscale del teléfono y deshabilita la regla amplia predeterminada `OpenSSH-Server-In-TCP` si existe. No instala características ni software.

El log se escribe en `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\logs\remote-admin-windows-<fecha>.log`. Para leer el último log:

```powershell
$log = Get-ChildItem "$env:LOCALAPPDATA\Xeon-Nexus-Sentinel\logs\remote-admin-windows-*.log" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
Get-Content $log.FullName
```

Si la cuenta estándar necesita conectarse también desde la laptop u otro equipo de administración, incluye la IP de ese dispositivo en una política de firewall revisada; no amplíes el alcance a toda la red sin evaluar las ACL. Revisa además que no haya otras reglas de entrada que permitan TCP/22 de forma general.

## HP ProLiant con AlmaLinux 9

Script: [`server/scripts/setup-remote-admin-almalinux.sh`](../../server/scripts/setup-remote-admin-almalinux.sh).

Si el repositorio no está clonado en el HP, copia el script desde Windows por una sesión SSH ya validada o usa un medio local:

```powershell
scp .\server\scripts\setup-remote-admin-almalinux.sh usuario-estandar@IP-DEL-HP:/tmp/setup-remote-admin-almalinux.sh
```

En el HP, ejecuta primero la auditoría sin cambios:

```bash
sudo bash /tmp/setup-remote-admin-almalinux.sh --check-only
```

Para aplicar, usa la IP Tailscale del Android y una cuenta Linux no-root existente:

```bash
sudo bash /tmp/setup-remote-admin-almalinux.sh \
  --apply \
  --phone-ip 100.x.x.x \
  --ssh-user usuario-estandar \
  --confirm-firewall-lockdown
```

La confirmación es obligatoria porque el script puede retirar las reglas generales `ssh` y `22/tcp` de la zona firewalld seleccionada y reemplazarlas por una regla limitada a la IP `/32` del teléfono. Otros clientes de esa misma zona, incluida la laptop, podrían perder SSH; ejecuta el cambio en una consola local y revisa las reglas directas y rich rules no administradas por el script. Si firewalld o Tailscale no están activos, el script aborta en vez de abrir un acceso alternativo.

El script habilita `tailscaled` y `sshd`, pero no ejecuta `tailscale up`, no instala RPM y no cambia `sshd_config`. Si el diagnóstico reporta acceso root o contraseñas, configura primero la autenticación segura de una cuenta no-root y revisa `PermitRootLogin`/`PasswordAuthentication`. No uses las credenciales históricas documentadas en otras páginas de la Wiki.

Como root, el log queda en `/var/log/xeon-sentinel/remote-admin-almalinux-<fecha>.log`; sin elevación, se guarda en `~/.local/state/xeon-sentinel/logs/`. Para leer el último log:

```bash
sudo bash -c 'log=$(ls -1t /var/log/xeon-sentinel/remote-admin-almalinux-*.log | head -n 1); cat "$log"'
```

## Pruebas de extremo a extremo desde Android

Cuando ambos nodos reporten Tailscale activo y SSH escuchando:

1. Apaga Wi-Fi en Android y habilita datos Telcel 5G.
2. Desde el cliente SSH, conéctate a la IP Tailscale de cada equipo con la cuenta estándar y su clave.
3. Acepta y verifica la huella de host por un canal confiable la primera vez.
4. Ejecuta `whoami` y `hostname`; confirma que el usuario no sea administrador/root.
5. Repite después de reiniciar Windows, el HP y el router. Confirma también que no se publicaron SSH, Cockpit ni RDP en la WAN.

Una auditoría local exitosa solo comprueba configuración y escucha local; no demuestra que Telcel, Tailscale ni las ACL permitan el acceso remoto. La prueba móvil y la ejecución sobre el HP físico siguen pendientes hasta correr los scripts en esos equipos.

## Límites operativos

- Los scripts no administran ni corrigen el estado de la batería CMOS, el UPS, la suspensión de Windows o el acceso fuera de banda a iLO.
- No habilitan Cockpit, escritorio remoto, TeamViewer, RustDesk, prompts del stack ni ejecución remota de comandos desde el dashboard.
- El script Linux elimina reglas generales de SSH solo de la zona elegida al aplicar; revisa todas las zonas y políticas de firewall si el servidor tiene otros clientes.
- El sistema Windows puede tener otras reglas de firewall para TCP/22; audítalas antes de viajar.
- Los logs registran comprobaciones y resultados, no contraseñas ni claves privadas.

Véase también [remote-admin-android-cloud-relay.md](./remote-admin-android-cloud-relay.md) para el análisis de arquitectura y los límites actuales del Relay.
