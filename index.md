# Índice Maestro del Grafo de Conocimiento (LLM Wiki)

Bienvenido a la memoria central de **Xeon-Nexus-Sentinel**. Este índice es la raíz de navegación para agentes de IA y desarrolladores.

---

## 🗺️ Mapa de Navegación del Ecosistema

```text
                           [index.md] (Raíz)
                               │
       ┌───────────────────────┼───────────────────────┐
       ▼                       ▼                       ▼
  [wiki/systems/]        [wiki/concepts/]        [wiki/entities/]
  - almalinux-daemon     - cpu-inference-tuning  - hp-server-node
  - cloud-relay-api      - randomx-isolation     - windows-laptop-node
  - nextjs-dashboard     - static-client-auth
                               │
                               ▼
                         [raw/ Documentación Inmutable]
                         - hp-ml150-g6-specs
                         - intel-xeon-lga1366
                         - free-tier-limits
```

---

## 📚 Catálogo de Documentos Compilados

### 1. Sistemas Operacionales (`wiki/systems/`)
* [almalinux-daemon.md](file:///wiki/systems/almalinux-daemon.md) — Agente en Python para recolección de telemetría de hardware y estado de procesos.
* [cloud-relay-api.md](file:///wiki/systems/cloud-relay-api.md) — Microservicio FastAPI para ingestión de telemetría y emisión de tokens de acceso en nubes gratuitas.
* [remote-admin-android-cloud-relay.md](file:///wiki/systems/remote-admin-android-cloud-relay.md) — Viabilidad del Cloud Relay como plano de control y acceso seguro desde Android con VPN, SSH/Cockpit y escritorio remoto.
* [remote-admin-setup-scripts.md](file:///wiki/systems/remote-admin-setup-scripts.md) — Enrolamiento Tailscale de Android y setup de Tailscale/OpenSSH restringido para Windows 11 y AlmaLinux 9, con auditorías y pruebas desde Telcel.
* [remote-prompt-dispatch.md](file:///wiki/systems/remote-prompt-dispatch.md) — Diseño e implementación del envío autenticado de prompts, orquestación híbrida (Ollama/Groq/NVIDIA) y lectura controlada de proyectos WSL por Tailscale.
* [remote-workspace-jobs-and-docker-testing.md](file:///wiki/systems/remote-workspace-jobs-and-docker-testing.md) — Análisis de ejecución remota en Fase 2, estado de Docker Desktop en Windows 11/WSL2 y diseño de Jobs asíncronos con allowlist para pruebas.
* [remote-mcp-over-tailscale.md](file:///wiki/systems/remote-mcp-over-tailscale.md) — Diferencia entre MCP stdio y HTTP remoto, publicación privada con Tailscale Serve y configuración para VS Code Copilot.
* [passive-income-bandwidth-sharing.md](file:///wiki/systems/passive-income-bandwidth-sharing.md) — Stack PacketStream + EarnApp (Docker), estado operativo y diseño de monitoreo remoto de contenedores y ganancias en el dashboard (README: `passive-income/README.md`).
* [nextjs-dashboard.md](file:///wiki/systems/nextjs-dashboard.md) — Frontend estático exportado para GitHub Pages con panel interactivo y gráficos en tiempo real.
* [headless-pxe-netboot.md](file:///wiki/systems/headless-pxe-netboot.md) — Servidor PXE/TFTP/HTTP autónomo y pipeline de despliegue desatendido para servidores sin monitor ni teclado.
* [local-autonomous-agent-stack-vixl-litellm.md](file:///wiki/systems/local-autonomous-agent-stack-vixl-litellm.md) — Stack de agente autónomo local con Vixl IDE, Aider CLI, LiteLLM Proxy, Ollama y servidores MCP.
* [litellm-opentelemetry-jaeger-observability.md](file:///wiki/systems/litellm-opentelemetry-jaeger-observability.md) — Trazado distribuido de LiteLLM con OpenTelemetry (`otlp_http` `:4318`) y Jaeger All-in-One (`:16686`).
* [LiteLLM multi-provider runbook](file:///wiki/runbooks/dsh-litellm-multi-provider.md) — Routing config for Ollama, NIM, Groq, optional OpenRouter
* [deepseek-harness-dsh.md](wiki/systems/deepseek-harness-dsh.md) — Instalación `@deepseek-ai/dsh@0.3.0-rc.4` en WSL2, aislamiento `web-0.3-test`, composición Cordis, advertencias `allowScripts` y catálogo LiteLLM.
* [dsh-orchestrator-plugin.md](wiki/systems/dsh-orchestrator-plugin.md) — Arquitectura planner-executor-review (`@aiwayds/dsh-orchestrator@1.8.1`), sincronización dual de config y riesgos en capas gratuitas.
* [dsh-local-scripts-and-automation.md](wiki/systems/dsh-local-scripts-and-automation.md) — Auditoría de `~/.dsh/`: `start-dsh-clean.sh`, `orchestrate-feature.py`, `migrate_dsh_llm_pi_ai.py`, perfiles y discrepancias detectadas.
* [agent-orchestration-bench.md](wiki/systems/agent-orchestration-bench.md) — Banco paralelo: LiteLLM nativo Windows (`custom_callbacks.py`, puente `:4001`), 6 alias, límites gratuitos, Codebase Memory `0.9.0` y resultados empíricos `n=10`.
* [ai-usage-observability-pipeline.md](wiki/systems/ai-usage-observability-pipeline.md) — Fase P1: `ai_usage_collector.py`, tabla `llm_usage_hourly`, `/api/ai/usage` + `/api/ai/summary` y panel `AiUsagePanel.tsx`.
* [ollama-agent-litellm-cbm-bridge.md](wiki/systems/ollama-agent-litellm-cbm-bridge.md) — Fase P2: prefijo `litellm:<alias>` (fail-closed a Ollama) y bridge read-only `/api/cbm/*` para Codebase Memory.
* [dsh-remote-control-plane.md](wiki/systems/dsh-remote-control-plane.md) — Fase P3: cola secuencial de 1 worker (`dsh_runner.py`), tabla `agent_runs`, `sync_dsh_runs.py` y panel `AgentRunsPanel.tsx`.
* [hybrid-cloud-inference-nvidia-nim.md](file:///wiki/systems/hybrid-cloud-inference-nvidia-nim.md) — Topología de inferencia híbrida con NVIDIA NIM, Moonshot Kimi K3 Pro (1M contexto) y LiteLLM Proxy.
* [github-copilot-byok-nvidia-groq.md](file:///wiki/systems/github-copilot-byok-nvidia-groq.md) — Diferencia entre el catálogo de Copilot y BYOK de VS Code para enrutar modelos NVIDIA NIM/Groq por LiteLLM; incluye resultados de validación local.
* [gemini-notebook-authentication.md](file:///wiki/systems/gemini-notebook-authentication.md) — Autenticación del MCP de NotebookLM y diferencias entre ejecutar la sincronización en Windows y WSL.

### 2. Conceptos y Protocolos de Ingeniería (`wiki/concepts/`)
* [cpu-inference-tuning.md](file:///wiki/concepts/cpu-inference-tuning.md) — Optimización de inferencia cuantizada (GGUF Q4_K_M) en arquitecturas Intel Xeon legadas sin AVX2.
* [randomx-cache-isolation.md](file:///wiki/concepts/randomx-cache-isolation.md) — Regla de afinidad y memoria caché L3 (2 MB por hilo) para minería RandomX y gobernanza con IA.
* [static-client-auth.md](file:///wiki/concepts/static-client-auth.md) — Esquema de autenticación criptográfica en el cliente mediante Web Crypto API y tokens JWT.
* [secrets-management-and-gitguardian.md](file:///wiki/concepts/secrets-management-and-gitguardian.md) — Gestión segura de credenciales, política de cero secretos y validación con GitGuardian y pre-commit hooks.
* [storage-optimization-and-gdrive-backup.md](file:///wiki/concepts/storage-optimization-and-gdrive-backup.md) — Optimización de disco local (Windows 11 / WSL2) y respaldos seguros en Google Drive con rclone (5 TiB).
* [execution-timeouts-and-anti-hang-patterns.md](file:///wiki/concepts/execution-timeouts-and-anti-hang-patterns.md) — Políticas estrictas de timeout y patrones anti-bloqueo en comandos de red y diagnóstico del agente.
* [strata-vs-ollama-inference.md](file:///wiki/concepts/strata-vs-ollama-inference.md) — Análisis arquitectónico de Strata Frameworks (MoE Qwen3.8/GLM), jerarquía de memoria y viabilidad frente a Ollama en CPU Xeon Nehalem.
* [server-memory-and-bios-governance.md](file:///wiki/concepts/server-memory-and-bios-governance.md) — Gobernanza de memoria DDR3 ECC (RDIMM vs UDIMM), reglas de coexistencia y configuración de arranque en BIOS y Smart Array P410.
* [headless-boot-diagnostics-and-telemetry.md](file:///wiki/concepts/headless-boot-diagnostics-and-telemetry.md) — Diagnóstico de arranque sin monitor, telemetría de capa física PHY (100M/1G) y automatización de inicio iPXE (sanboot).
* [local-vlm-hallucinations-and-autonomous-harness-limits.md](file:///wiki/concepts/local-vlm-hallucinations-and-autonomous-harness-limits.md) — Límites de modelos VLM locales (8B), riesgos en harnesses autónomos y la paradoja de la verificación humana.
* [dual-mcp-governance-ollama-and-nvidia.md](file:///wiki/concepts/dual-mcp-governance-ollama-and-nvidia.md) — Gobernanza dual de inferencia secundaria (Ollama Local vs NVIDIA NIM) y mandato de auto-indexación en Codebase Memory.
* [vixl-agent-no-response-troubleshooting.md](file:///wiki/concepts/vixl-agent-no-response-troubleshooting.md) — Diagnóstico de turnos agénticos sin respuesta, tool calls ausentes y fallos de sandbox en Vixl.
* [token-orchestration-and-budget.md](file:///wiki/concepts/token-orchestration-and-budget.md) — Matriz de asignación por categoría, bloques de contexto por stack, telemetría JSONL (alerta 20%) y extracción granular `#L<inicio>-L<fin>`.
* [dsh-remote-connection-and-security.md](wiki/concepts/dsh-remote-connection-and-security.md) — Diagnóstico de la advertencia loopback (`127.0.0.1:3080`) en `dsh web`, rechazo de wildcards (`--host`) y acceso multi-dispositivo seguro con Tailscale.
* [unified-remote-ai-agent-stack.md](wiki/concepts/unified-remote-ai-agent-stack.md) — Arquitectura en 3 planos (Zero Trust) y hoja de ruta P0–P3 para conectar Next.js con `dsh`, Codebase Memory, LiteLLM, Supabase, Render, NVIDIA NIM, Groq y Ollama.
* [remote-service-lifecycle-and-prompt-dispatch.md](wiki/concepts/remote-service-lifecycle-and-prompt-dispatch.md) — Matriz de servicios controlables desde Next.js + Tailscale (Windows vs WSL2), 3 vías para enviar prompts a `dsh`/LiteLLM y checklist operativo.

### 2.1. Guías y Síntesis (`wiki/guides/`, `wiki/synthesis/`)
* [wiki/guides/README.md](file:///wiki/guides/README.md) — Índice de guías operativas paso a paso.
* [tailscale-proliant-enrollment.md](file:///wiki/guides/tailscale-proliant-enrollment.md) — Guía reproducible y rollback para enrolar el HP ProLiant ML150 G6 en Tailscale.
* [wiki/synthesis/README.md](file:///wiki/synthesis/README.md) — Índice de síntesis transversales del ecosistema.
* [weekly-telemetry-audit-2026-w49.md](file:///wiki/synthesis/weekly-telemetry-audit-2026-w49.md) — Auditoría semanal de telemetría JSONL (2026 W49): consumo por proveedor, latencias y tasa de fallback.
* [telemetry-evolution-and-external-consumers.md](file:///wiki/synthesis/telemetry-evolution-and-external-consumers.md) — Indicadores antes/después (colectores, relay, Supabase, dashboard) y contrato de lectura para DeepSeek harness (`dsh`) y otros servicios externos.

### 3. Entidades de Hardware e Infraestructura (`wiki/entities/`)
* [hp-server-node.md](file:///wiki/entities/hp-server-node.md) — Servidor empresarial HP ProLiant ML150 G6 en modo headless con AlmaLinux 9 Minimal.
* [windows-laptop-node.md](file:///wiki/entities/windows-laptop-node.md) — Estación de trabajo Windows 11 con Antigravity IDE, Ollama y consola de administración remota.

### 4. Especificaciones y Referencias Inmutables (`raw/`)
* [hp-ml150-g6-specs.md](file:///raw/hardware/hp-ml150-g6-specs.md) — Manual de especificaciones y capacidades del servidor HP ProLiant ML150 G6.
* [intel-xeon-lga1366.md](file:///raw/hardware/intel-xeon-lga1366.md) — Características de arquitectura Nehalem/Westmere (SSE4.2, NUMA triple canal).
* [free-tier-limits.md](file:///raw/cloud/free-tier-limits.md) — Cuotas y límites operativos de Koyeb, Zeabur, Render y GitHub Pages.
* [mystnodes-deployment.md](file:///wiki/raw/mystnodes-deployment.md) — Guía de despliegue de nodos MystNodes en Windows 11 y AlmaLinux 9.

---

## 🛠️ Bitácora y Operaciones
* [AGENTS.md](file:///AGENTS.md) — Directivas y reglas estrictas para agentes de IA.
* [SPEC.md](file:///SPEC.md) — Esquema OKF v0.2 de la memoria de conocimiento.
* [log.md](file:///log.md) — Bitácora de cambios y decisiones técnicas.
- [Guía de Expansión de Hardware, Despliegue de LLMs SSE4.2 y Orquestación Cripto](wiki/concepts/hardware-upgrades-and-crypto-orchestration.md)
- [Nodo de Trabajo: Laptop THUNDEROBOT ZERO](wiki/entities/thunderobot-laptop-node.md)
- [Arquitectura Híbrida: Laptop RTX 4060 + Servidor HP 24/7](wiki/concepts/hybrid-ai-and-crypto-synergy.md)
- [Topología de Red Autónoma: Repetidor AC1200 y Multi-ISP](wiki/systems/dual-wan-and-repeater-network-topology.md)
- [Stack de Agente Autónomo Local: Vixl, LiteLLM y Ollama](wiki/systems/local-autonomous-agent-stack-vixl-litellm.md)
