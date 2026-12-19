---
type: system
title: "DeepSeek Harness (dsh) 0.3.0-rc.4 en WSL2"
description: "Análisis modular de instalación, aislamiento de perfiles Cordis, integración LiteLLM y operación de DeepSeek Harness (@deepseek-ai/dsh@0.3.0-rc.4) en WSL2."
tags: [deepseek-harness, dsh, wsl2, node-24, cordis, litellm, profiles, ai-agents]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# DeepSeek Harness (`dsh`) `0.3.0-rc.4` en WSL2

Análisis técnico y operativo del despliegue de **DeepSeek Harness** (`@deepseek-ai/dsh@0.3.0-rc.4`) como entorno web de orquestación agéntica en WSL2 (Ubuntu), aislado mediante el perfil de pruebas `web-0.3-test`.

> Documentación relacionada:
> - Plugin orquestador: [dsh-orchestrator-plugin.md](dsh-orchestrator-plugin.md)
> - Acceso remoto, pairing y seguridad: [dsh-remote-connection-and-security.md](../concepts/dsh-remote-connection-and-security.md)
> - Enrutamiento LiteLLM multi-provider: [dsh-litellm-multi-provider.md](../runbooks/dsh-litellm-multi-provider.md)
> - Consumo de telemetría externa desde `dsh`: [telemetry-evolution-and-external-consumers.md](../synthesis/telemetry-evolution-and-external-consumers.md)

---

## 1. Entorno de ejecución e instalación

| Componente | Valor verificado |
| :--- | :--- |
| Runtime | Node.js `v24.24.0` (`nvm use 24`, `nvm alias default 24`) |
| Gestor de paquetes | `npm v11.21.3` |
| Paquete global | `@deepseek-ai/dsh@0.3.0-rc.4` (`665` paquetes agregados en `46 s`) |
| Binario en WSL | `/home/merolhack/.nvm/versions/node/v24.24.0/bin/dsh` |
| Comando de inicio | `dsh --profile web-0.3-test` |
| Directorio de estado | `~/.dsh/` (`profiles/`, `sessions/`, `attachments/`, `storages/`) |

### Advertencias relevantes durante `npm install -g`

1. **Bloqueo de scripts post-instalación (`allowScripts` en npm 11):**
   Al instalar `0.3.0-rc.4`, npm 11 no ejecutó automáticamente los scripts de 4 dependencias:
   - `@deepseek-ai/dsh-subprocess-local@0.3.0-rc.4` (`postinstall: node scripts/ensure-spawn-helper.mjs`)
   - `koffi@3.1.1` (`install: node ./cnoke.cjs -P . -D src/koffi --prebuild --release`)
   - `node-pty@1.2.0-beta.15` (`install: node scripts/prebuild.js || node-gyp rebuild; postinstall: node scripts/post-install.js`)
   - `protobufjs@7.6.6` (`postinstall: node scripts/postinstall`)

   **Impacto operativo:** si fallan terminales interactivas (PTY) o el arranque de subprocesos locales en WSL, ejecutar la reinstalación autorizando explícitamente esos paquetes:

   ```bash
   npm install -g @deepseek-ai/dsh@0.3.0-rc.4 \
     --allow-scripts=@deepseek-ai/dsh-subprocess-local,koffi,node-pty,protobufjs
   ```

2. **Deprecación menor:** `node-domexception@1.0.0` (inofensiva; sugiere usar `DOMException` nativo de Node.js).

3. **Shells no interactivas:** en llamadas directas desde Windows PowerShell hacia WSL (`wsl.exe -- which dsh`), el shim de `nvm` no se carga en `PATH`; para automatización usar la ruta absoluta de Node 24 o invocar dentro de shell de login.

---

## 2. Estrategia de aislamiento de perfiles y respaldos

Antes de actualizar a la versión release candidate (`0.3.0-rc.4`), se clonó el perfil productivo y se respaldaron las sesiones:

```bash
cp -r ~/.dsh/profiles/web ~/.dsh/profiles/web-0.3-test
cp -r ~/.dsh/sessions ~/.dsh/sessions.bak
```

### Comparativa entre perfiles (`~/.dsh/profiles/`)

| Atributo | `web` (base previa) | `web-0.3-test` (`0.3.0-rc.4`) |
| :--- | :--- | :--- |
| Bundles en `package.json` | `@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-web-app`, `@lovedolove/dsh-codebase-memory-mcp` | `@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-web-app`, `@aiwayds/dsh-orchestrator` (`1.8.1`) |
| Dependencias extra | `dsh-at-file`, `dsh-browser`, `dsh-hud`, `@lovedolove/dsh-codebase-memory-mcp` | Solo `@aiwayds/dsh-orchestrator` |
| Modelo por defecto | `litellm` → `nemotron-lightning-nvidia` (según runbook 2026-12-15) | `dsh-orchestrator` → `orchestrator` (planner/executor) |
| Catálogo LiteLLM | 5 modelos (`qwen3`, 3 NIM, `groq-gpt-oss-120b`) | 6 modelos (agrega `cohere-command-a-plus`) |

**Deriva detectada:** `web-0.3-test` no hereda actualmente `@lovedolove/dsh-codebase-memory-mcp`, `dsh-at-file`, `dsh-browser` ni `dsh-hud`. Si se promueve `web-0.3-test` a perfil principal, conviene evaluar la reincorporación de `dsh-codebase-memory-mcp` para mantener alineación con el grafo semántico del repositorio.

---

## 3. Arquitectura de composición Cordis

En `dsh`, `~/.dsh/profiles/web-0.3-test/cordis.yml` permanece vacío (`[]`) de forma intencional. El árbol efectivo de configuración se compone en capas ordenadas:

```text
[package.json -> dsh.profile.bundles]
   1. @deepseek-ai/dsh-base
   2. @deepseek-ai/dsh-web-app
   3. @aiwayds/dsh-orchestrator
            │
            ▼
[~/.dsh/profiles/web-0.3-test/cordis.patch.yml]   (override del perfil)
            │
            ▼
[--patch <ruta>.yml]                              (overlays opcionales CLI)
```

### Observación crítica sobre política global de sandbox

El archivo global `~/.dsh/cordis.patch.yml` (fuera del perfil) define actualmente:

```yaml
- id: sandbox-policy
  name: '@deepseek-ai/dsh-sandbox-policy'
  config:
    mode: workspace-write
    workspaceRoot: /home/merolhack/fl/dqro.mx
```

**Implicación:** aunque la UI muestra múltiples workspaces (`merolhack`, `freelancemexico`, `agent-orchestration-bench`, `xeon-nexus-sentinel`, `dqro.mx`, `Ungrouped`), la política global fija `workspaceRoot` en `/home/merolhack/fl/dqro.mx`. Al trabajar en `xeon-nexus-sentinel` u otros repositorios, validar con `--dump-config` que las escrituras respeten el workspace activo y no queden bloqueadas o mal acotadas.

---

## 4. Integración con LiteLLM en `web-0.3-test`

La entrada `id: llm-pi-ai` (`@deepseek-ai/dsh-llm-pi-ai`) en `~/.dsh/profiles/web-0.3-test/cordis.patch.yml` apunta al gateway local LiteLLM:

- `displayName`: `LiteLLM bench`
- `api`: `openai-completions`
- `baseURL`: `http://127.0.0.1:4000/v1`
- Autenticación: referenciada vía variable de entorno (`apiKeyEnv`), **nunca** escrita en texto plano.
- Timeouts: `streamIdleTimeoutMs: 1200000` y `timeoutMs: 1200000` (20 min).

| Model ID | Nombre visible | `contextWindow` | Notas |
| :--- | :--- | ---: | :--- |
| `qwen3-agent-no-think` | Qwen3 8B local | `8192` | Alineado con `Modelfile.8k` / RTX 4060 8 GB |
| `kimi-k3-pro-nvidia` | Kimi K3 Pro (NIM) | `131072` | Contexto largo vía NVIDIA NIM |
| `nemotron-super-vl-nvidia` | Nemotron Super VL (NIM) | `131072` | Multimodal / visión |
| `nemotron-lightning-nvidia` | Nemotron Lightning (NIM) | `131072` | Executor activo en `dsh-orchestrator` |
| `groq-gpt-oss-120b` | Groq gpt-oss-120b | `131072` | Capa gratuita con rate limits estrictos |
| `cohere-command-a-plus` | Cohere Command A+ free tier | `436000` | Nuevo en `web-0.3-test`; planner activo |

---

## 5. Referencia rápida de CLI y diagnóstico

```bash
# Iniciar UI web (por defecto abre navegador en Windows vía WSL2)
dsh --profile web-0.3-test

# Iniciar sin abrir navegador (ideal en sesiones SSH/automatizadas)
dsh --profile web-0.3-test --no-open

# Inspeccionar árbol compuesto efectivo (sin exponer secretos en commits)
dsh --profile web-0.3-test --dump-config

# Inspeccionar esquema JSON de configuración sin montar plugins
dsh --profile web-0.3-test --dump-config-schema

# Inspeccionar configuración por defecto sin cordis.patch.yml
dsh --profile web-0.3-test --dump-default-config

# Instalar/actualizar plugins en un perfil específico
dsh plugin --profile web-0.3-test add <paquete>
```

### Controles de higiene y seguridad
- Permisos `chmod 600` (`-rw-------`) ya aplicados en `~/.dsh/.credentials.yaml` y `~/.dsh/profiles/web-0.3-test/cordis.patch.yml`.
- **Nunca** versionar ni pegar en la wiki la URL con token efímero que imprime el arranque (`http://127.0.0.1:3080/?token=<REDACTED>`).
- Si se requiere exponer la UI más allá de `127.0.0.1`, seguir la guía [dsh-remote-connection-and-security.md](../concepts/dsh-remote-connection-and-security.md).
