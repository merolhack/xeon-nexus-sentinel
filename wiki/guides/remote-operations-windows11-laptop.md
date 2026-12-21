---
type: guide
title: "Operación Remota en Laptop Windows 11: Energía, Windows Update, Antigravity y Next.js"
description: "Guía modular para dejar la laptop Windows 11 lista para operación remota continua (Antigravity Remote Control y Next.js en Render + LiteLLM/dsh/Ollama/NIM/Groq), con scripts de validación y energía, pausa de Windows Update, prueba móvil y riesgos."
tags: [windows11, powercfg, windows-update, tailscale, antigravity, nextjs, render, litellm, dsh, ollama, remote-operations]
created: 2026-12-20
updated: 2026-12-20
status: active
related:
  - wiki/guides/remote-operations-p0-p2-checklist.md
  - wiki/guides/common-operations-prompts-and-executors.md
  - wiki/systems/remote-admin-setup-scripts.md
  - wiki/entities/windows-laptop-node.md
---

# Operación Remota en Laptop Windows 11

Guía práctica para mantener la estación **Windows 11 + WSL2** disponible para desarrollo y monitoreo remoto sin suspensiones, hibernaciones ni reinicios inesperados por actualizaciones.

---

## 1. Objetivo de las dos herramientas de operación remota

1. **Antigravity IDE (`Remote Control`):** aprovechando su **cuota semanal** para tareas de arquitectura, cambios multi-archivo, revisión de diffs, commits y coordinación de Windows 11 + WSL2 desde el teléfono o un navegador remoto.
2. **Dashboard Next.js (GitHub Pages / Render):** plano de observabilidad (Cloud Relay con JWT) y control privado por **Tailscale Serve (`tailnet only`)** conectado a **LiteLLM (`:4000`)**, **DeepSeek Harness (`dsh`, `:3080` → `:8443`)**, **Ollama local (`:11434`)**, **NVIDIA NIM** y **Groq** (capa gratuita), ideal para consultas rápidas, `propose_diff`, control de servicios allowlisted y jobs secuenciales `dsh`.

---

## 2. Prevención de reinicios por Windows Update (acción manual)

Windows no permite pausar completamente las actualizaciones de forma fiable solo por script en todas las ediciones; requiere configuración manual en la UI:

1. Abrir **Configuración → Windows Update**.
2. En **Pausar actualizaciones**, extender la pausa **hasta después del 28 de diciembre de 2026** (repetir si se aproxima la fecha límite).
3. En **Opciones avanzadas → Horas activas**, habilitar ajuste manual cubriendo la ventana diaria principal de trabajo (ejemplo actual detectado: `ActiveHoursStart: 8`, `ActiveHoursEnd: 1`, `IsActiveHoursEnabled` sin definir explícitamente → activarlo).
4. En **Opciones avanzadas**, desactivar **Reinicio lo antes posible si es necesario para instalar una actualización** y verificar que no exista aviso de reinicio pendiente.

---

## 3. Comandos PowerShell: validación y energía

### A. Validación de solo lectura (`validar-remoto.ps1`)
Revisa en una sola pasada: reinicio pendiente (CBS/WU/`PendingFileRenameOperations`), pausa de Windows Update y horas activas, energía (`STANDBYIDLE`, `VIDEOIDLE`, `LIDACTION`), servicio/procesos clave (`Tailscale`, `Antigravity`, `ollama`, `litellm`, `dsh`), puertos locales (`4000`, `8443`, `8765`, `11434`, `3080`), estado de `tailscale` / `tailscale serve`, conectividad TCP a `1.1.1.1:443`, adaptadores activos y estado Git.

```powershell
powershell -ExecutionPolicy Bypass -File .\validar-remoto.ps1
```

*Notas prácticas:*
- Si `LIDACTION` aparece vacío con `powercfg /query`, consultar con **`powercfg /qh SCHEME_CURRENT SUB_BUTTONS LIDACTION`** (en algunos planes como `Gaming` está oculto por defecto).
- En la sección 8, en este equipo el repo vive en WSL2 (`\\wsl.localhost\ubuntu-20.04\home\merolhack\fl\xeon-nexus-sentinel`), no en `$env:USERPROFILE\fl\xeon-nexus-sentinel`.
- Los puertos de servicios dentro de WSL2 (`8765` `ollama-agent`, `3080` `dsh web`) pueden no aparecer en `Get-NetTCPConnection` de Windows aunque respondan por Tailscale Serve o dentro de WSL2.

### B. Aplicar política de energía con corriente (`aplicar-energia.ps1`)
Reversible en **Configuración → Sistema → Energía y batería**:

```powershell
powercfg /x monitor-timeout-ac 0
powercfg /x standby-timeout-ac 0
powercfg /x hibernate-timeout-ac 0
powercfg -setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg -SetActive SCHEME_CURRENT
```

---

## 4. Interpretación de resultados y línea base verificada (2026-12-20)

Regla de lectura de `powercfg`: **`Current AC Power Setting Index: 0x00000000`** significa **Nunca / No hacer nada** con cargador conectado (CA).

| Parámetro (plan `Gaming`) | Antes | Después | Significado |
| :--- | :---: | :---: | :--- |
| `STANDBYIDLE` (CA) | `0x00000000` | `0x00000000` | Suspensión = **Nunca** |
| `HIBERNATEIDLE` (CA) | — | `0x00000000` | Hibernación = **Nunca** |
| `VIDEOIDLE` (CA) | `0x00000384` (900 s / 15 min) | **`0x00000000`** | Apagado de pantalla = **Nunca** |
| `LIDACTION` (CA, vía `/qh`) | oculto en `/query` | **`0x00000000`** | Cerrar tapa = **No hacer nada** *(batería DC sigue en `0x00000001` = Suspender)* |

Estado adicional observado en la misma corrida:
- **Reinicio pendiente:** `OK` (sin reinicio pendiente de WU/CBS; `PendingFileRenameOperations` presente).
- **Windows Update:** **`PauseUpdatesExpiryTime: 2027-01-06T03:43:36Z`** (**completado** — pausado más allá del `28 dic 2026`), `ActiveHoursStart: 8`, `ActiveHoursEnd: 17`.
- **Tailscale:** servicio `Running` (`Automatic`), 2 nodos activos (`windows` + `android`), `tailscale serve` configurado `tailnet only` (`:443` → `:8765`, `:8443` → `:3080`).
- **Suite E2E BDD en producción (`2026-12-20 21:49`, `12/12 PASS`, `17 s`):** Render `/api/health` `200` (`0.3 s`, `supabase=True`, JWT `401`), LiteLLM `:4000` `200`, Ollama `:11434` `200`, Tailscale Serve `401` sin auth, `/api/models` (`6` `litellm:*`), `/api/services` (`5` servicios, `dsh-web: running`), `/api/cbm/projects` (`22`), allowlist `403`, `/api/agents/jobs` (`16` repos), job `dsh` real (`202` → `cancelled`, `rc=-15`) y `/api/chat` `propose_diff` SSE (`stack=python`).
- **Red:** salida TCP `1.1.1.1:443` → `True` (`Wi-Fi` `136 Mbps`, `Ethernet 2` `1 Gbps`).

---

## 5. Prueba remota desde celular con datos móviles (4G/5G)

1. Desactivar Wi-Fi en el teléfono Android (quedar solo con **datos móviles**) y confirmar **Tailscale** conectado (**sin Exit Node** en la laptop para no alterar IPs residenciales de ingresos pasivos).
2. Abrir **Antigravity Remote Control** y confirmar respuesta en una sesión activa.
3. Abrir el **dashboard Next.js** (GitHub Pages / Render), conectar el perfil del agente por `https://<tu-nodo>.<tailnet>.ts.net` y comprobar:
   - `GET /api/models` (`HTTP 200`, 6 alias `litellm:*`).
   - `GET /api/services` (`HTTP 200`, estado de los 5 servicios allowlisted).
   - Acceso a `https://<tu-nodo>.<tailnet>.ts.net:8443` (`dsh web`, sin guardar `?token=` en el navegador ni en la wiki).
4. Cerrar la tapa de la laptop conectada a corriente durante 2–3 minutos y repetir el paso 3 para confirmar que sigue viva sin suspenderse.

---

## 6. Riesgos operativos y mitigaciones

| Riesgo | Impacto | Mitigación |
| :--- | :--- | :--- |
| **Corte de luz** | Apagado abrupto o agotamiento de batería (al pasar a DC `LIDACTION` suspende) | Mantener cargador conectado; considerar no-break (UPS) para módem + laptop si habrá ausencias largas. |
| **Caída de Internet / ISP** | Pérdida de Tailscale, Remote Control y APIs cloud | Si hay conexión por cable (`Ethernet 2`), preferirla sobre Wi-Fi para estabilidad; `ollama` local sigue funcionando en LAN si aplica. |
| **Sobrecalentamiento (tapa cerrada)** | Throttling térmico o daño en pantalla/teclado al operar bajo carga GPU (`RTX 4060`) | Si `VIDEOIDLE=0` y la tapa se cierra, vigilar ventilación (base elevada, salidas despejadas), reducir brillo al mínimo o dejar la tapa entreabierta durante inferencia prolongada. |
| **Reinicio automático de Windows Update** | Cierra `LiteLLM`, `Ollama`, `Antigravity` y sesiones WSL2 | Pausar actualizaciones hasta después del `28 dic 2026`, activar Horas activas y desactivar reinicio automático. |
