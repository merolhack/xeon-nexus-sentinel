# Índice Maestro del Grafo de Conocimiento (LLM Wiki)

Bienvenido a la memoria central de **Xeon-Nexus-Sentinel**. Este índice es la raíz de navegación para agentes de IA y desarrolladores.

---

## 🗺️ Mapa de Navegación del Ecosistema

```text
                           [wiki/index.md]
                               │
       ┌───────────────────────┼───────────────────────┐
       ▼                       ▼                       ▼
  [wiki/systems/]        [wiki/concepts/]        [wiki/entities/]
  - almalinux-daemon     - cpu-inference-tuning  - hp-server-node
  - cloud-relay-api      - randomx-isolation     - windows-laptop-node
  - nextjs-dashboard     - static-client-auth
                               │
                               ▼
                         [wiki/raw/ Documentación Inmutable]
                         - hp-ml150-g6-specs
                         - intel-xeon-lga1366
                         - free-tier-limits
```

---

## 📚 Catálogo de Documentos Compilados

### 1. Sistemas Operacionales (`wiki/systems/`)
* [almalinux-daemon.md](systems/almalinux-daemon.md) — Agente en Python para recolección de telemetría de hardware y estado de procesos.
* [cloud-relay-api.md](systems/cloud-relay-api.md) — Microservicio FastAPI para ingestión de telemetría y emisión de tokens de acceso en nubes gratuitas.
* [remote-admin-android-cloud-relay.md](systems/remote-admin-android-cloud-relay.md) — Viabilidad del Cloud Relay como plano de control y acceso seguro desde Android con VPN, SSH/Cockpit y escritorio remoto.
* [remote-admin-setup-scripts.md](systems/remote-admin-setup-scripts.md) — Enrolamiento Tailscale de Android y setup de Tailscale/OpenSSH restringido para Windows 11 y AlmaLinux 9, con auditorías y pruebas desde Telcel.
* [remote-prompt-dispatch.md](systems/remote-prompt-dispatch.md) — Diseño e implementación del envío autenticado de prompts, orquestación híbrida (Ollama/Groq/NVIDIA) y lectura controlada de proyectos WSL por Tailscale.
* [remote-workspace-jobs-and-docker-testing.md](systems/remote-workspace-jobs-and-docker-testing.md) — Análisis de ejecución remota en Fase 2, estado de Docker Desktop en Windows 11/WSL2 y diseño de Jobs asíncronos con allowlist para pruebas.
* [remote-mcp-over-tailscale.md](systems/remote-mcp-over-tailscale.md) — Diferencia entre MCP stdio y HTTP remoto, publicación privada con Tailscale Serve y configuración para VS Code Copilot.
* [passive-income-bandwidth-sharing.md](systems/passive-income-bandwidth-sharing.md) — Stack PacketStream + EarnApp (Docker), estado operativo y diseño de monitoreo remoto de contenedores y ganancias en el dashboard (README: `passive-income/README.md`).
* [nextjs-dashboard.md](systems/nextjs-dashboard.md) — Frontend estático exportado para GitHub Pages con panel interactivo y gráficos en tiempo real.
* [headless-pxe-netboot.md](systems/headless-pxe-netboot.md) — Servidor PXE/TFTP/HTTP autónomo y pipeline de despliegue desatendido para servidores sin monitor ni teclado.
* [local-autonomous-agent-stack-vixl-litellm.md](systems/local-autonomous-agent-stack-vixl-litellm.md) — Stack de agente autónomo local con Vixl IDE, Aider CLI, LiteLLM Proxy, Ollama y servidores MCP.
* [litellm-opentelemetry-jaeger-observability.md](systems/litellm-opentelemetry-jaeger-observability.md) — Trazado distribuido de LiteLLM con OpenTelemetry (`otlp_http` `:4318`) y Jaeger All-in-One (`:16686`).
* [LiteLLM multi-provider runbook](runbooks/dsh-litellm-multi-provider.md) — Routing config for Ollama, NIM, Groq, optional OpenRouter
* [deepseek-harness-dsh.md](systems/deepseek-harness-dsh.md) — Instalación `@deepseek-ai/dsh@0.3.0-rc.4` en WSL2, aislamiento `web-0.3-test`, composición Cordis, advertencias `allowScripts` y catálogo LiteLLM.
* [dsh-orchestrator-plugin.md](systems/dsh-orchestrator-plugin.md) — Arquitectura planner-executor-review (`@aiwayds/dsh-orchestrator@1.8.1`), sincronización dual de config y riesgos en capas gratuitas.
* [dsh-local-scripts-and-automation.md](systems/dsh-local-scripts-and-automation.md) — Auditoría de `~/.dsh/`: `start-dsh-clean.sh`, `orchestrate-feature.py`, `migrate_dsh_llm_pi_ai.py`, perfiles y discrepancias detectadas.
* [agent-orchestration-bench.md](systems/agent-orchestration-bench.md) — Banco paralelo: LiteLLM nativo Windows (`custom_callbacks.py`, puente `:4001`), 6 alias, límites gratuitos, Codebase Memory `0.9.0` y resultados empíricos `n=10`.
* [ai-usage-observability-pipeline.md](systems/ai-usage-observability-pipeline.md) — Fase P1: `ai_usage_collector.py`, tabla `llm_usage_hourly`, `/api/ai/usage` + `/api/ai/summary` y panel `AiUsagePanel.tsx`.
* [ollama-agent-litellm-cbm-bridge.md](systems/ollama-agent-litellm-cbm-bridge.md) — Fase P2: prefijo `litellm:<alias>` (fail-closed a Ollama) y bridge read-only `/api/cbm/*` para Codebase Memory.
* [dsh-remote-control-plane.md](systems/dsh-remote-control-plane.md) — Fase P3: cola secuencial de 1 worker (`dsh_runner.py`), tabla `agent_runs`, `sync_dsh_runs.py` y panel `AgentRunsPanel.tsx`.
* [local-services-control-panel.md](systems/local-services-control-panel.md) — Fase 2: control allowlisted de servicios WSL2 (`services_ctl.py`, `/api/services/*`) y panel `ServicesControlPanel.tsx`.
* [hybrid-cloud-inference-nvidia-nim.md](systems/hybrid-cloud-inference-nvidia-nim.md) — Topología de inferencia híbrida con NVIDIA NIM, Moonshot Kimi K3 Pro (1M contexto) y LiteLLM Proxy.
* [github-copilot-byok-nvidia-groq.md](systems/github-copilot-byok-nvidia-groq.md) — Diferencia entre el catálogo de Copilot y BYOK de VS Code para enrutar modelos NVIDIA NIM/Groq por LiteLLM; incluye resultados de validación local.
* [gemini-notebook-authentication.md](systems/gemini-notebook-authentication.md) — Autenticación del MCP de NotebookLM y diferencias entre ejecutar la sincronización en Windows y WSL.

### 2. Conceptos y Protocolos de Ingeniería (`wiki/concepts/`)
* [cpu-inference-tuning.md](concepts/cpu-inference-tuning.md) — Optimización de inferencia cuantizada (GGUF Q4_K_M) en arquitecturas Intel Xeon legadas sin AVX2.
* [randomx-cache-isolation.md](concepts/randomx-cache-isolation.md) — Regla de afinidad y memoria caché L3 (2 MB por hilo) para minería RandomX y gobernanza con IA.
* [static-client-auth.md](concepts/static-client-auth.md) — Esquema de autenticación criptográfica en el cliente mediante Web Crypto API y tokens JWT.
* [secrets-management-and-gitguardian.md](concepts/secrets-management-and-gitguardian.md) — Gestión segura de credenciales, política de cero secretos y validación con GitGuardian y pre-commit hooks.
* [storage-optimization-and-gdrive-backup.md](concepts/storage-optimization-and-gdrive-backup.md) — Optimización de disco local (Windows 11 / WSL2) y respaldos seguros en Google Drive con rclone (5 TiB).
* [execution-timeouts-and-anti-hang-patterns.md](concepts/execution-timeouts-and-anti-hang-patterns.md) — Políticas estrictas de timeout y patrones anti-bloqueo en comandos de red y diagnóstico del agente.
* [strata-vs-ollama-inference.md](concepts/strata-vs-ollama-inference.md) — Análisis arquitectónico de Strata Frameworks (MoE Qwen3.8/GLM), jerarquía de memoria y viabilidad frente a Ollama en CPU Xeon Nehalem.
* [server-memory-and-bios-governance.md](concepts/server-memory-and-bios-governance.md) — Gobernanza de memoria DDR3 ECC (RDIMM vs UDIMM), reglas de coexistencia y configuración de arranque en BIOS y Smart Array P410.
* [headless-boot-diagnostics-and-telemetry.md](concepts/headless-boot-diagnostics-and-telemetry.md) — Diagnóstico de arranque sin monitor, telemetría de capa física PHY (100M/1G) y automatización de inicio iPXE (sanboot).
* [local-vlm-hallucinations-and-autonomous-harness-limits.md](concepts/local-vlm-hallucinations-and-autonomous-harness-limits.md) — Límites de modelos VLM locales (8B), riesgos en harnesses autónomos y la paradoja de la verificación humana.
* [dual-mcp-governance-ollama-and-nvidia.md](concepts/dual-mcp-governance-ollama-and-nvidia.md) — Gobernanza dual de inferencia secundaria (Ollama Local vs NVIDIA NIM) y mandato de auto-indexación en Codebase Memory.
* [vixl-agent-no-response-troubleshooting.md](concepts/vixl-agent-no-response-troubleshooting.md) — Diagnóstico de turnos agénticos sin respuesta, tool calls ausentes y fallos de sandbox en Vixl.
* [token-orchestration-and-budget.md](concepts/token-orchestration-and-budget.md) — Matriz de asignación por categoría, bloques de contexto por stack, telemetría JSONL (alerta 20%) y extracción granular `#L<inicio>-L<fin>`.
* [dsh-remote-connection-and-security.md](concepts/dsh-remote-connection-and-security.md) — Diagnóstico de la advertencia loopback (`127.0.0.1:3080`) en `dsh web`, rechazo de wildcards (`--host`) y acceso multi-dispositivo seguro con Tailscale.
* [unified-remote-ai-agent-stack.md](concepts/unified-remote-ai-agent-stack.md) — Arquitectura en 3 planos (Zero Trust) y hoja de ruta P0–P3 para conectar Next.js con `dsh`, Codebase Memory, LiteLLM, Supabase, Render, NVIDIA NIM, Groq y Ollama.
* [remote-service-lifecycle-and-prompt-dispatch.md](concepts/remote-service-lifecycle-and-prompt-dispatch.md) — Matriz de servicios controlables desde Next.js + Tailscale (Windows vs WSL2), 3 vías para enviar prompts a `dsh`/LiteLLM y checklist operativo.
* [ollama-vram-cold-load-timeouts.md](concepts/ollama-vram-cold-load-timeouts.md) — Comportamiento de carga fría en VRAM (RTX 4060 `8 GB`, `qwen3:8b-8k` `6.18 GB`): timeouts iniciales `>25–30 s` vs `83–285 ms` en caliente, diagnóstico y mitigaciones.
* [dsh-litellm-troubleshooting-and-quirks.md](concepts/dsh-litellm-troubleshooting-and-quirks.md) — Matriz consolidada de fallos y soluciones de DSH `0.3.0-rc.4`, LiteLLM Windows, Ollama, NIM, Groq, Cohere, Codebase Memory y Docker/WSL2 (incluye endpoints de media y reglas no aplicables).

### 2.1. Guías y Síntesis (`wiki/guides/`, `wiki/synthesis/`)
* [wiki/guides/README.md](guides/README.md) — Índice de guías operativas paso a paso.
* [tailscale-proliant-enrollment.md](guides/tailscale-proliant-enrollment.md) — Guía reproducible y rollback para enrolar el HP ProLiant ML150 G6 en Tailscale.
* [remote-operations-p0-p2-checklist.md](guides/remote-operations-p0-p2-checklist.md) — Checklist vigente (P0–P2): planos Zero Trust, arranque de `ollama-agent` y `dsh web`, contratos verificados, Fase P2 HP ProLiant y mitigación de riesgos.
* [common-operations-prompts-and-executors.md](guides/common-operations-prompts-and-executors.md) — Matriz multi-stack (WordPress/Node.js/Python) de prompts por ejecutor, compatibilidad de repos en `/home/merolhack/fl/` y benchmark `Planner`/`Executor` en `dsh-orchestrator`.
* [remote-operations-windows11-laptop.md](guides/remote-operations-windows11-laptop.md) — Operación remota en laptop Windows 11: energía CA (`0x00000000`), pausa de Windows Update, scripts PowerShell, prueba móvil 4G/5G y riesgos (luz/internet/calor).
* [wiki/synthesis/README.md](synthesis/README.md) — Índice de síntesis transversales del ecosistema.
* [weekly-telemetry-audit-2026-w49.md](synthesis/weekly-telemetry-audit-2026-w49.md) — Auditoría semanal de telemetría JSONL (2026 W49): consumo por proveedor, latencias y tasa de fallback.
* [telemetry-evolution-and-external-consumers.md](synthesis/telemetry-evolution-and-external-consumers.md) — Indicadores antes/después (colectores, relay, Supabase, dashboard) y contrato de lectura para DeepSeek harness (`dsh`) y otros servicios externos.

### 3. Entidades de Hardware e Infraestructura (`wiki/entities/`)
* [hp-server-node.md](entities/hp-server-node.md) — Servidor empresarial HP ProLiant ML150 G6 en modo headless con AlmaLinux 9 Minimal.
* [windows-laptop-node.md](entities/windows-laptop-node.md) — Estación de trabajo Windows 11 con Antigravity IDE, Ollama y consola de administración remota.

### 4. Especificaciones y Referencias Inmutables (`wiki/raw/`)
* [hp-ml150-g6-specs.md](raw/hardware/hp-ml150-g6-specs.md) — Manual de especificaciones y capacidades del servidor HP ProLiant ML150 G6.
* [intel-xeon-lga1366.md](raw/hardware/intel-xeon-lga1366.md) — Características de arquitectura Nehalem/Westmere (SSE4.2, NUMA triple canal).
* [free-tier-limits.md](raw/cloud/free-tier-limits.md) — Cuotas y límites operativos de Koyeb, Zeabur, Render y GitHub Pages.
* [mystnodes-deployment.md](raw/mystnodes-deployment.md) — Guía de despliegue de nodos MystNodes en Windows 11 y AlmaLinux 9.
* [runbook-operacion-remota-p0-p2-nextjs-ia.md](raw/runbook-operacion-remota-p0-p2-nextjs-ia.md) — *(Histórico)* Runbook original P0–P2; vigente ingerido en [remote-operations-p0-p2-checklist.md](guides/remote-operations-p0-p2-checklist.md).
* [dsh-litellm-ollama-lessons-learned.md](raw/dsh-litellm-ollama-lessons-learned.md) — *(Histórico)* Compendio multi-proyecto DSH/LiteLLM/Ollama/NIM; vigente ingerido en [dsh-litellm-troubleshooting-and-quirks.md](concepts/dsh-litellm-troubleshooting-and-quirks.md).
* [common-operations.md](raw/common-operations.md) — *(Histórico)* Runbook base de 8 operaciones comunes; vigente ingerido en [common-operations-prompts-and-executors.md](guides/common-operations-prompts-and-executors.md).

---

## 🛠️ Bitácora y Operaciones
* [AGENTS.md](../AGENTS.md) — Directivas y reglas estrictas para agentes de IA.
* [SPEC.md](../SPEC.md) — Esquema OKF v0.2 de la memoria de conocimiento.
* [log.md](log.md) — Bitácora de cambios y decisiones técnicas.
- [Guía de Expansión de Hardware, Despliegue de LLMs SSE4.2 y Orquestación Cripto](concepts/hardware-upgrades-and-crypto-orchestration.md)
- [Nodo de Trabajo: Laptop THUNDEROBOT ZERO](entities/thunderobot-laptop-node.md)
- [Arquitectura Híbrida: Laptop RTX 4060 + Servidor HP 24/7](concepts/hybrid-ai-and-crypto-synergy.md)
- [Topología de Red Autónoma: Repetidor AC1200 y Multi-ISP](systems/dual-wan-and-repeater-network-topology.md)
- [Stack de Agente Autónomo Local: Vixl, LiteLLM y Ollama](systems/local-autonomous-agent-stack-vixl-litellm.md)

## Income Automation & Passive-Income Validation
- [passive-income-validation-prompt.md](passive-income-validation-prompt.md) — Validation prompt (`2026-12-31`)
- [passive-income-validation-response.md](passive-income-validation-response.md) — Grounded Gemini Notebook validation response (`2026-12-31`)

## 6-Project Synchronized Run Backup & ProLiant CPU Fit (2026-12-31)
- [run-2026-12-31/README.md](synthesis/run-2026-12-31/README.md) — Common index of the 2026-12-31 run across all 6 projects (`dqro`, `freelancemexico`, `cadensa`, `mach`, `sat-fiscal`, `xeon`)
- [run-2026-12-31/proliant-cpu-analysis-and-project-fit.md](synthesis/run-2026-12-31/proliant-cpu-analysis-and-project-fit.md) — HP ProLiant CPU models (`E5504`, `Dual E5504`, `Dual X5670`, `Dual X5675`) vs `THUNDEROBOT ZERO` (`i9-13900HX + RTX 4060`) workload placement & CFE economics
- Per-project modules: [dqro-mx.md](synthesis/run-2026-12-31/dqro-mx.md) | [freelancemexico.md](synthesis/run-2026-12-31/freelancemexico.md) | [cadensa-web.md](synthesis/run-2026-12-31/cadensa-web.md) | [mach-playbook.md](synthesis/run-2026-12-31/mach-playbook.md) | [sat-fiscal-toolkit.md](synthesis/run-2026-12-31/sat-fiscal-toolkit.md) | [xeon-nexus-sentinel.md](synthesis/run-2026-12-31/xeon-nexus-sentinel.md)
