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

## Estado y enrolamiento del teléfono Android

Las capturas del 2026-11-30 muestran Android 15 con Tailscale 1.104.7: se aceptó el permiso del perfil VPN, se autenticó una cuenta y el dispositivo llegó a estado **Connected**. Esto confirma que el teléfono se incorporó a la tailnet; no prueba que la laptop o el servidor ya estén conectados ni que SSH funcione desde la red móvil. El correo, nodekey y dirección privada Tailscale visibles en las capturas se omiten de la Wiki.

En el teléfono:

1. Instala la app oficial [Tailscale para Android](https://play.google.com/store/apps/details?id=com.tailscale.ipn) y autentícate con la identidad que usarás en Windows y AlmaLinux.
2. Acepta el permiso de Android para crear la conexión VPN y confirma **Connected**.
3. Mantén **Exit node: None**. No hace falta enrutar todo el tráfico de Internet por casa para alcanzar los otros dispositivos de la tailnet.
4. Mantén **Allow LAN access** desactivado salvo que necesites acceder a otros equipos de la LAN doméstica que no estén en Tailscale.
5. La captura muestra Tailscale DNS activo. **Remote client logging** aparece habilitado; desactívalo después del diagnóstico salvo que necesites enviar registros a Tailscale con conocimiento de que son datos de diagnóstico.
6. Copia la IP Tailscale del teléfono solo al parámetro local `-PhoneTailscaleIp` o `--phone-ip` cuando apliques el firewall. No la guardes en Git, Wiki, capturas compartidas ni logs.

Guía oficial: [instalar Tailscale en Android](https://tailscale.com/docs/install/android). Revisa en la consola de administración de Tailscale que cada dispositivo esperado aparezca en la misma tailnet.

## Windows 11

Script: [`scripts/setup-remote-admin-windows.ps1`](../../scripts/setup-remote-admin-windows.ps1).

1. Descarga el instalador oficial desde [Tailscale para Windows](https://tailscale.com/download/windows), instálalo e inicia sesión en la misma tailnet que Android.
2. Confirma que el icono de Tailscale indique conexión y que la laptop aparezca en la consola de administración. No configures un exit node para este uso.
3. Instala **OpenSSH Server** desde **Configuración → Sistema → Características opcionales → Agregar una característica** si todavía no aparece. Crea/elige una cuenta local estándar y configura autenticación SSH con clave pública; no uses una cuenta administradora ni root.

Abre PowerShell como administrador desde la raíz del repositorio. La auditoría inicial no cambia servicios ni firewall:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-remote-admin-windows.ps1
```

`-ExecutionPolicy Bypass` aplica solo al proceso lanzado; no cambia la política global del equipo. Si CHECK-ONLY confirma Tailscale activo y OpenSSH instalado, abre PowerShell **como administrador** y aplica la regla restringida a la IP Tailscale del Android y a una cuenta local estándar existente:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-remote-admin-windows.ps1 -Apply -PhoneTailscaleIp 100.x.x.x -SshUser usuario-estandar
```

El script comprueba Windows, OpenSSH Server, Tailscale, la cuenta local y el puerto TCP/22. En modo de aplicación habilita `sshd` al inicio, crea una regla TCP/22 limitada a la IP Tailscale del teléfono y deshabilita la regla amplia predeterminada `OpenSSH-Server-In-TCP` si existe. No instala características ni software. Revisa también otras reglas de firewall que pudieran permitir SSH sin esa restricción.

El log se escribe en `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\logs\remote-admin-windows-<fecha>.log`. Para leer el último log:

```powershell
$log = Get-ChildItem "$env:LOCALAPPDATA\Xeon-Nexus-Sentinel\logs\remote-admin-windows-*.log" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
Get-Content $log.FullName
```

### Resultado CHECK-ONLY en Windows 11 (2026-11-30, 13:05)

La ejecución desde PowerShell usando la ruta UNC de WSL terminó con `PASS=2`, `WARN=4`, `FAIL=0` y código de salida `0`. Se confirmaron Windows 11 Pro y privilegios de administrador. Las advertencias indican prerequisitos pendientes: no está instalado OpenSSH Server, Tailscale no fue detectado, no existe el servicio `sshd` y todavía no hay una conexión TCP local a `localhost:22`. El puerto cerrado es esperable antes de instalar y configurar SSH.

CHECK-ONLY no modificó servicios ni firewall. Instala OpenSSH Server desde Características opcionales, instala e inicia sesión en Tailscale y vuelve a ejecutar CHECK-ONLY. Solo después de validar una cuenta local estándar con clave pública procede con `-Apply`. Esta auditoría no demuestra conectividad desde Android ni desde Telcel.

Si la cuenta estándar necesita conectarse también desde la laptop u otro equipo de administración, incluye la IP de ese dispositivo en una política de firewall revisada; no amplíes el alcance a toda la red sin evaluar las ACL. Revisa además que no haya otras reglas de entrada que permitan TCP/22 de forma general.

## HP ProLiant con AlmaLinux 9

Script: [`server/scripts/setup-remote-admin-almalinux.sh`](../../server/scripts/setup-remote-admin-almalinux.sh).

AlmaLinux 9 deriva de RHEL y está cubierto por la guía de instalación de Tailscale para Linux. Este procedimiento usa el repositorio RPM estable para CentOS 9/RHEL 9 y limita la descarga del archivo del repositorio a 10 segundos:

```bash
sudo curl --fail --location --silent --show-error --max-time 10 \
  --output /etc/yum.repos.d/tailscale.repo \
  https://pkgs.tailscale.com/stable/centos/9/tailscale.repo
sudo dnf --setopt=timeout=10 --setopt=retries=0 install tailscale openssh-server
sudo systemctl enable --now tailscaled sshd
timeout 10s sudo tailscale up
timeout 5s tailscale status
timeout 5s tailscale ip -4
```

Completa el login que indique `tailscale up` con la misma identidad del teléfono. Si el comando alcanza su timeout, consulta `tailscale status` antes de repetirlo. La IP devuelta identifica el servidor dentro de la tailnet; mantenla fuera de archivos públicos, Wiki y logs. No uses `tailscale set --ssh` como sustituto del usuario limitado y la regla firewalld de este procedimiento.

Si el repositorio no está clonado en el HP, copia el script desde Windows por una sesión SSH ya validada o usa un medio local:

```powershell
scp .\server\scripts\setup-remote-admin-almalinux.sh usuario-estandar@IP-DEL-HP:/tmp/setup-remote-admin-almalinux.sh
```

Antes de restringir el firewall, crea una cuenta no-root, instala una clave SSH pública para ella y confirma que la configuración efectiva de `sshd` no permite login root por contraseña. La instalación previa de OpenSSH no configura esas políticas. Ejecuta primero la auditoría sin cambios:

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

La confirmación es obligatoria porque el script puede retirar las reglas generales `ssh` y `22/tcp` de la zona firewalld seleccionada y reemplazarlas por una regla limitada a la IP `/32` del teléfono. Otros clientes de esa misma zona, incluida la laptop, podrían perder SSH; ejecuta el cambio en una consola local o con un canal de recuperación disponible y revisa las reglas directas y rich rules no administradas por el script. Si firewalld o Tailscale no están activos, el script aborta en vez de abrir un acceso alternativo.

El script habilita `tailscaled` y `sshd`, pero no ejecuta `tailscale up`, no instala RPM y no cambia `sshd_config`. Si el diagnóstico reporta acceso root o contraseñas, configura primero la autenticación segura de una cuenta no-root y revisa `PermitRootLogin`/`PasswordAuthentication`. Verifica y rota cualquier credencial histórica antes de habilitar SSH.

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

Una auditoría local exitosa solo comprueba configuración y escucha local; no demuestra que Telcel, Tailscale ni las ACL permitan el acceso remoto. El estado **Connected** del Android solo prueba el teléfono. La prueba móvil y la ejecución sobre el HP físico siguen pendientes hasta que ambos nodos estén enrolados y se complete la prueba SSH desde Telcel.

### Revalidación local del 2026-11-30

- Windows 11 Pro (13:05): CHECK-ONLY terminó con PASS=1, WARN=4, FAIL=0. Tailscale y el servicio `sshd` no estaban disponibles; consultar la característica opcional OpenSSH requirió elevación. No se aplicaron cambios.
- Windows 11 Pro (14:57, tras instalar y conectar Tailscale): Se verificó en vivo el servicio `Tailscale` (`Running`), el binario `C:\Program Files\Tailscale\tailscale.exe` y el estado `BackendState=Running` (`SelfOnline=True`), detectando al nodo `android` en línea dentro de la misma tailnet (`Online=True`). El servicio `sshd` sigue sin instalarse (`NotInstalled`) y el HP ProLiant (AlmaLinux 9) aún no aparece enrolado en la tailnet. Se omiten correos, nodekeys e IPs privadas Tailscale.
- Ubuntu 20.04 en WSL: `bash -n` pasó y CHECK-ONLY terminó con PASS=0, WARN=7, FAIL=0 porque el sistema no es AlmaLinux 9 y no tiene los servicios/firewall esperados. Esto valida sintaxis y ejecución en WSL, no el HP.
- HP ProLiant AlmaLinux 9: no se ejecutó el script en el servidor físico en esta revalidación.

Los logs de ambas auditorías locales se leyeron. Repite CHECK-ONLY en los hosts correctos antes de usar `--apply`; el resultado de WSL nunca debe interpretarse como estado del HP.

## Límites operativos

- Los scripts no administran ni corrigen el estado de la batería CMOS, el UPS, la suspensión de Windows o el acceso fuera de banda a iLO.
- No habilitan Cockpit, escritorio remoto, TeamViewer, RustDesk, prompts del stack ni ejecución remota de comandos desde el dashboard.
- El script Linux elimina reglas generales de SSH solo de la zona elegida al aplicar; revisa todas las zonas y políticas de firewall si el servidor tiene otros clientes.
- No habilites SSH hasta rotar credenciales históricas, usar una cuenta no-root y probar autenticación por clave. No almacenes secretos en la Wiki ni en Git.
- El sistema Windows puede tener otras reglas de firewall para TCP/22; audítalas antes de viajar.
- Los logs registran comprobaciones y resultados, no contraseñas ni claves privadas.

Véase también [remote-admin-android-cloud-relay.md](./remote-admin-android-cloud-relay.md) para el análisis de arquitectura y los límites actuales del Relay.

## Fuentes oficiales de instalación

- [Tailscale para Windows](https://tailscale.com/docs/install/windows)
- [Tailscale para Linux (RHEL y derivados)](https://tailscale.com/docs/install/linux)
- [Repositorio RPM estable para CentOS 9](https://pkgs.tailscale.com/stable/centos/9/tailscale.repo)
- [Tailscale para Android](https://tailscale.com/docs/install/android)
