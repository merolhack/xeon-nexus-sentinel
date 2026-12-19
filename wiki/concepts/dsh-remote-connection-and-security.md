---
type: concept
title: "Conexión Remota, Pairing y Seguridad en DeepSeek Harness Web"
description: "Diagnóstico de la advertencia de dirección loopback en dsh web (127.0.0.1:3080), rechazo de wildcards (--host) y opciones seguras de acceso multi-dispositivo con Tailscale."
tags: [deepseek-harness, dsh, remote-access, security, tailscale, wsl2, pairing, tls]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Conexión Remota, Pairing y Seguridad en DeepSeek Harness Web

Análisis del mensaje de advertencia en **Settings → Remote connection** al iniciar `dsh --profile web-0.3-test` en WSL2, basado en la captura de UI verificada el 2026-12-19 y los flags reales de `@deepseek-ai/dsh@0.3.0-rc.4`.

> Relacionado:
> - Sistema principal: [deepseek-harness-dsh.md](../systems/deepseek-harness-dsh.md)
> - Publicación privada con Tailscale Serve: [remote-mcp-over-tailscale.md](../systems/remote-mcp-over-tailscale.md)
> - Enrolamiento Tailscale y OpenSSH: [remote-admin-setup-scripts.md](../systems/remote-admin-setup-scripts.md)

---

## 1. Hallazgos observados al iniciar `dsh web`

Al ejecutar `dsh --profile web-0.3-test` en WSL2, la CLI reporta:

```text
dsh web: http://127.0.0.1:3080/?token=<REDACTED>
dsh web: opening the default browser; pass --no-open to disable
```

En la interfaz **Settings → Remote connection** (navegador Chrome en Windows):
- **Advertencia amarilla:** *"This address cannot be used to sign in from another device; configure a reachable address, such as a LAN address or an already configured public or VPN address."*
- **Access address:** `http://127.0.0.1:3080/?token=<REDACTED>` (botón `Copy link`).
- **Pairing requests:** flujo de emparejamiento por comparación de códigos antes de aprobar otro dispositivo.
- **Device management:** `Chrome on Windows • Online • This device`.

> **Higiene de secretos:** tanto la salida de consola como la captura muestran un token de acceso en el query string (`?token=...`). Nunca debe almacenarse sin redactar en la wiki, commits, issues ni capturas públicas.

---

## 2. Por qué funciona en Windows Chrome pero no en otros dispositivos

1. **Loopback aislado (`127.0.0.1`):** el servidor web de `dsh` escucha por defecto exclusivamente en la interfaz loopback local.
2. **Reenvío WSL2 → Windows host:** Windows Chrome alcanza `http://127.0.0.1:3080` gracias al forwarding de localhost entre WSL2 y el host Windows (`Chrome on Windows • Online • This device`), por lo que la sesión local opera sin configuración adicional.
3. **Bloqueo intencional de wildcards:** según `dsh --profile web-0.3-test --help`, el parámetro `--host` **rechaza direcciones comodín** (`0.0.0.0` o `::`). Exige una única literal IPv4 o IPv6 concreta de una interfaz local para evitar exposición accidental en todas las redes.
4. **Inalcanzable para LAN/móvil:** cualquier otro equipo (Android, laptop secundaria o servidor AlmaLinux) interpreta `127.0.0.1` como su propia máquina, no como la estación WSL2.

---

## 3. Flags relevantes de red y confianza en `dsh web`

| Flag | Comportamiento verificado (`0.3.0-rc.4`) |
| :--- | :--- |
| `--host <host>` | Dirección de bind concreta IPv4/IPv6 de una interfaz local (rechaza wildcards) |
| `--port <port>` | Puerto de escucha (default `3080`; `0` elige puerto libre) |
| `--no-open` | No abre el navegador por defecto |
| `--public-url <url>` | Anuncia la raíz HTTP(S) pública/VPN en salida, `runtime-context` y `DSH_WEB_URL`; **no otorga confianza por sí sola** |
| `--trusted-host <authority...>` | Autoridades extra (`host` o `host:port`, repetible) aceptadas por el filtro de confianza `/api` |
| `--tls-cert <file>` / `--tls-key <file>` | Habilita HTTPS nativo con certificado PEM y llave privada sin cifrar |

---

## 4. Matriz de opciones según escenario

| Opción | Configuración | Seguridad | Cuándo usarla |
| :--- | :--- | :--- | :--- |
| **A. Solo local (actual)** | `dsh --profile web-0.3-test` (`127.0.0.1:3080`) | Muy alta (mínima superficie) | Desarrollo diario desde Windows Chrome |
| **B. VPN privada Tailscale (recomendada para móvil/remoto)** | `dsh --profile web-0.3-test --host <TAILSCALE_IP> --no-open` (o con `--tls-cert`/`--tls-key`) | Alta (tráfico cifrado WireGuard dentro del tailnet) | Acceso ocasional desde Android o equipo remoto ya enrolado |
| **C. Tailscale Serve / Reverse proxy HTTPS** | Mantener bind loopback + `--public-url https://<HOST>.ts.net --trusted-host <HOST>.ts.net --no-open` | Alta (TLS automático + control de autoridad en `/api`) | Acceso multi-dispositivo persistente sin exponer puertos LAN |
| **D. IP LAN directa** | `--host <IP_LAN>` (HTTP plano) | Baja/media (token viaja sin TLS en red local) | **No recomendada** salvo pruebas breves en red aislada |

---

## 5. Checklist de seguridad al habilitar acceso remoto

1. Preferir **Opción A** mientras no exista necesidad real de operar `dsh` desde Android u otro host.
2. Si se habilita acceso remoto, usar **Tailscale** (ya desplegado en el ecosistema Xeon-Nexus-Sentinel) y **nunca** abrir el puerto `3080` hacia Internet público en el router.
3. No confundir `--public-url` con autenticación: siempre combinar proxy HTTPS con `--trusted-host <authority>` explícito.
4. Revisar periódicamente **Settings → Remote connection → Device management** y aprobar **Pairing requests** solo tras comparar el código entre ambos dispositivos.
5. Mantener `dsh` en versión `0.3.0-rc.4` bajo perfil de prueba hasta validar que los cambios de red y plugins (`dsh-orchestrator`) sean estables.
