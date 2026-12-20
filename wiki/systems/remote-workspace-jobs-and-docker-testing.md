---
type: system
title: "Ejecución Remota de Cambios y Pruebas Docker desde Android (Fase 2)"
description: "Análisis técnico de entorno Docker Desktop en Windows 11/WSL2, riesgos de timeouts SSE, aislamiento de comandos y arquitectura propuesta de Jobs asíncronos para Fase 2"
tags: [docker, wsl2, remote-jobs, testing, dqro, security, phase-2, architecture]
created: 2026-11-30
updated: 2026-11-30
---

# Ejecución Remota de Cambios y Pruebas Docker desde Android (Fase 2)

## 1. Estado Actual vs. Fase 2

En la **Fase 1** (implementada y verificada en producción sobre GitHub Pages + Tailscale Serve), [OllamaConsole](../../dashboard/src/components/OllamaConsole.tsx) y `ollama-agent/` operan estrictamente en **solo lectura**: permiten listar los 17 proyectos de `/home/merolhack/fl`, leer hasta 5 archivos seguros (≤ 24 KB, bloqueando `.env`, `wp-config.php`, `*.pem`, `*.key`, `*.token` y traversal `..`) y solicitar análisis o propuestas de cambio (`mode: "propose_diff"`) mediante orquestación híbrida (Ollama local + Groq + NVIDIA NIM).

Actualmente el agente **no** modifica archivos en disco, **no** ejecuta `git` y **no** invoca `docker` ni suites de pruebas. Este documento analiza qué ocurriría al habilitar la **Fase 2** (aplicar parches y ejecutar pruebas unitarias/Docker sobre la laptop Windows 11 desde Android) y define la arquitectura segura recomendada.

---

## 2. Diagnóstico Real del Entorno Windows 11 + WSL2 + Docker

Inspección directa efectuada el 2026-11-30 en la estación Windows 11 (i9-13900HX, 32 GB DDR5, RTX 4060 8 GB VRAM) y en el proyecto de referencia `dqro.mx`:

| Recurso / Verificación | Estado Observado | Implicación Operativa |
|---|---|---|
| `Docker Desktop.exe` en Windows | Instalado en `C:\Program Files\Docker\Docker\` | Disponible en el host, pero requiere inicio activo. |
| Servicio `com.docker.service` / Pipe Linux | `Stopped`; `npipe:////./pipe/dockerDesktopLinuxEngine` no disponible | Cualquier prueba Docker falla de inmediato si Docker Desktop no se inició antes. |
| Binario `docker` en WSL (`Ubuntu-20.04`) | No encontrado mientras Docker Desktop está apagado | La integración WSL2 de Docker solo se expone cuando Docker Desktop está en ejecución. |
| Runtime `php` en WSL (`Ubuntu-20.04`) | No instalado nativamente en WSL | `dqro.mx` depende del contenedor `dqro-wordpress` (`wordpress:php8.3-apache`) para ejecutar `php -l` y `wp-cli`. |
| Almacenamiento libre en `C:\` | `32.18 GB` libres | Suficiente para `mariadb:10.11` + `wordpress:php8.3-apache`, pero exige limpieza periódica para evitar saturación de `ext4.vhdx`. |
| `dqro.mx/scripts/test-local.sh` | Arranca `docker compose up -d` (timeout 30 s), instala `wp-cli` si falta y ejecuta lint PHP 8.3 + checks | Puede tardar entre 40 segundos y varios minutos según el estado de caché y contenedores. |

---

## 3. Riesgos y Cuellos de Botella Identificados

1. **Daemon Docker apagado o reinicio de Windows:**
   * Si la laptop se reinicia o Docker Desktop se cierra antes de viajar, `docker-probe.sh` aborta con error de daemon no disponible.
   * Las pruebas de lógica pura (`unittest`, `tsc --noEmit`, `node --test`) deben permanecer desacopladas de Docker para poder ejecutarse aun con Docker detenido.
2. **Incompatibilidad de SSE síncrono con ejecuciones de varios minutos:**
   * El transporte actual `/api/chat` por SSE tiene timeout de inactividad de 45 s en el navegador (`ollama.ts`).
   * Levantar contenedores, provisionar `wp-cli` y correr `test:local` o Playwright E2E excede fácilmente ese margen; además, una micro-desconexión 4G/Telcel o el bloqueo de pantalla del teléfono rompería el stream y perdería el log de pruebas.
3. **Contención de RAM y VRAM (`32 GB` DDR5 / `8 GB` VRAM):**
   * `Docker Desktop (WSL2 vmmem)` + `mariadb` + `wordpress` + Chromium/Playwright consumen varios GB de RAM.
   * Orquestar el razonamiento en la nube (**Groq** / **NVIDIA NIM**) evita cargar `qwen3:8b-agent` (~5.6 GB VRAM) en paralelo con pruebas pesadas de Docker.
4. **Riesgo de scripts destructivos o de despliegue en `package.json`:**
   * En proyectos como `dqro.mx`, `package.json` mezcla scripts de validación (`test:local`, `test:config`, `test:cabeceras`) con acciones irreversibles o productivas (`deploy:ionos` por SFTP, `docker:prune` global sobre volúmenes/imágenes de otros proyectos).
   * Permitir que el LLM invoque shell arbitraria pondría en riesgo producción y otros contenedores locales.
5. **Puente Windows ↔ WSL:**
   * `ollama-agent` corre actualmente como proceso Python en Windows, mientras que los pipelines como `test-local.sh` requieren entorno Bash en `Ubuntu-20.04` con integración Docker WSL2 activa.

---

## 4. Arquitectura Propuesta para Fase 2 (Edición Controlada + Jobs Asíncronos)

Para habilitar cambios reales y pruebas Docker desde el celular de forma segura, se divide la operación en tres etapas explícitas con intervención humana:

```text
[1. Proponer Diff] ──► [2. Aplicar en rama aislada] ──► [3. Job Asíncrono Allowlist] ──► [4. Commit Humano]
   (Ya activo)           (git branch / worktree)         (POST /api/jobs → poll)       (Sin push ni SFTP)
```

### 4.1. Aplicación controlada de parches (`POST /api/projects/{project}/apply-patch`)
* El agente **no** edita directamente sobre `main` ni `master`.
* Crea o reutiliza una rama aislada (ej. `mobile/<fecha>`) o `git worktree`, aplica el diff validado contra archivos permitidos (manteniendo el bloqueo de `.env`, `wp-config.php`, `*.pem`, `*.key`) y devuelve el `git diff` resultante al Dashboard.

### 4.2. Runner de Jobs Asíncronos con Allowlist por Proyecto
En lugar de usar SSE síncrono, incorporar un gestor local de trabajos en `ollama-agent/`:
* **`POST /api/jobs`:** Recibe `{ project, profile_id }` (nunca un comando libre) y devuelve inmediatamente `{ job_id, status: "queued" }`.
* **`GET /api/jobs/{job_id}`:** Devuelve `{ status: "queued" | "running" | "passed" | "failed", exit_code, duration_s, log_tail }`, tolerando desconexiones 4G y cambios de pestaña en Android.
* **Catálogo cerrado de perfiles permitidos (sin shell libre):**
  * **`xeon-nexus-sentinel`:** `ollama-agent-unittest` (`python -m unittest`), `dashboard-build` (`npx tsc --noEmit && npm run build`).
  * **`dqro.mx` (rápido sin Docker):** `test:config`, `test:cabeceras`, `test:domicilio`.
  * **`dqro.mx` (Docker):** `test:local` (con pre-chequeo de `docker info`, timeout acotado por etapa y desmontaje opcional `docker compose down --remove-orphans` al finalizar para proteger los 32 GB libres en `C:\`).
* **Comandos estrictamente prohibidos desde el agente móvil:** `deploy:ionos`, `docker:prune` global, `git push --force` y cualquier edición o lectura de credenciales.

### 4.3. Gestión del daemon Docker Desktop
Antes de ejecutar un perfil etiquetado `requires_docker: true`:
1. Comprobar `docker info` con timeout de 5 s.
2. Si el daemon está apagado, decidir por configuración explícita del nodo (`ALLOW_DOCKER_AUTOSTART=true|false`):
   * Si es `false` (por defecto): devolver error claro `Docker Desktop está detenido en Windows` sin mutar servicios.
   * Si es `true`: lanzar `Docker Desktop.exe` y esperar de forma acotada (máximo 45 s) hasta que el pipe responda antes de iniciar `docker compose up -d`.

---

## 5. Siguientes Pasos Propuestos (Hoja de Ruta)

1. **Consolidación operativa actual (Corto plazo):**
   * En Chrome Android, guardar explícitamente el perfil del nodo (`Guardar perfil`) para que `localStorage` persista entre recargas y autoconecte sin mostrar el aviso de Google Password Manager.
   * Rotar el `OLLAMA_AGENT_TOKEN` actual (actualizando `.env`, `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\ollama-agent.token` y el perfil guardado en Android).
   * Crear un lanzador persistente / tarea programada de usuario en Windows para que `ollama-agent` (`127.0.0.1:8765`, leyendo `.env`) arranque automáticamente al iniciar sesión sin depender de una terminal interactiva.
   * Evaluar la confirmación e ingreso en Git de los cambios locales pendientes (`ollama-agent/`, `.env.example`, `wiki/`, `wiki/log.md`, `AGENTS.md`).
2. **Implementación de Fase 2 (Edición + Runner de Pruebas):**
   * Definir archivo de manifiesto seguro por proyecto (allowlist de comandos de validación y flag `requires_docker`).
   * Implementar `POST /api/projects/{project}/apply-patch` sobre rama temporal aislada.
   * Implementar la cola local de Jobs asíncronos (`POST /api/jobs`, `GET /api/jobs/{id}`) en `ollama-agent` y el panel de resultados/logs en `OllamaConsole.tsx`.
   * Probar en vivo con `xeon-nexus-sentinel` (sin Docker) y luego con `dqro.mx` (`test:local` con Docker Desktop activo).
3. **Expansión al nodo HP ProLiant (AlmaLinux 9):**
   * Instalar Tailscale y ejecutar [setup-remote-admin-almalinux.sh](../../server/scripts/setup-remote-admin-almalinux.sh) en el servidor físico para habilitar administración SSH/Cockpit desde Android por Telcel 5G.
   * Opcionalmente desplegar una instancia separada de `ollama-agent` con usuario sin privilegios en AlmaLinux 9 para añadirla como segundo perfil en el selector del Dashboard.

Véase también [remote-prompt-dispatch.md](./remote-prompt-dispatch.md) para la especificación de la Fase 1 y [hybrid-cloud-inference-nvidia-nim.md](./hybrid-cloud-inference-nvidia-nim.md) para los modelos cloud configurados.
