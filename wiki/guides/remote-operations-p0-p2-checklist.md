---
type: guide
title: "Checklist Operativo Remoto (P0–P2): Next.js, Tailscale, dsh y HP ProLiant"
description: "Guía vigente y condensada para operar el plano de control privado, levantar servicios tras reinicio, integrar el HP ProLiant (Fase P2) y mitigar riesgos operativos."
tags: [runbook, operations, tailscale, nextjs, ollama-agent, dsh, almalinux, checklist]
created: 2026-12-20
updated: 2026-12-20
status: active
sources:
  - wiki/raw/runbook-operacion-remota-p0-p2-nextjs-ia.md
related:
  - wiki/concepts/unified-remote-ai-agent-stack.md
  - wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md
  - wiki/systems/local-services-control-panel.md
  - wiki/guides/tailscale-proliant-enrollment.md
---

# Checklist Operativo Remoto (P0–P2)

Síntesis vigente del runbook histórico [runbook-operacion-remota-p0-p2-nextjs-ia.md](../raw/runbook-operacion-remota-p0-p2-nextjs-ia.md). Las fases **P0–P1** y la suite **`BDD-1`..`BDD-9`** ya quedaron validadas el `2026-12-20` (commit `17e1c66`, ver `wiki/log.md`).

---

## 1. Planos de control Zero Trust

1. **Plano 1 — Observabilidad pública (Next.js + Render + Supabase Postgres 17):** telemetría agregada (`llm_usage_hourly`, `agent_runs`, `container_traffic_daily`, `myst_node_daily`). **Nunca** transporta prompts, código ni credenciales.
2. **Plano 2 — Control privado (`Tailscale Serve`, `tailnet only`, sin Funnel):**
   - `https://<nodo>.<tailnet>.ts.net` → `127.0.0.1:8765` (`ollama-agent`, auth Bearer).
   - `https://<nodo>.<tailnet>.ts.net:8443` → `127.0.0.1:3080` (`dsh web`).
3. **Plano 3 — Inferencia local/unificada (Windows 11):** `LiteLLM Proxy (:4000)` + `Ollama (:11434)` alcanzables desde WSL2 en `127.0.0.1` (`networkingMode=mirrored`).

---

## 2. Arranque rápido tras reinicio o cancelación de daemons

En **WSL2**:

```bash
# 1. Pre-chequeo rápido (timeouts cortos obligatorios)
curl -s --max-time 5 -o /dev/null -w "ollama-agent :8765 -> HTTP %{http_code}\n" 127.0.0.1:8765/api/models
curl -s --max-time 5 -o /dev/null -w "LiteLLM      :4000 -> HTTP %{http_code}\n" 127.0.0.1:4000/health/liveliness
curl -s --max-time 5 -o /dev/null -w "Ollama       :11434 -> HTTP %{http_code}\n" 127.0.0.1:11434/api/version

# 2. Levantar ollama-agent sin heredar tokens viejos de la shell
env -u OLLAMA_AGENT_TOKEN bash scripts/start-ollama-agent.sh

# 3. Levantar dsh web (elegir una sola forma según el perfil):
#    Perfil custom (SIN subcomando `web`):
dsh --profile web-0.3-test --no-open \
  --public-url "https://<nodo>.<tailnet>.ts.net:8443" \
  --trusted-host "<nodo>.<tailnet>.ts.net:8443"
#    Perfil default (CON subcomando `web`, ej. wrapper start-dsh-clean.sh):
dsh web --no-open \
  --public-url "https://<nodo>.<tailnet>.ts.net:8443" \
  --trusted-host "<nodo>.<tailnet>.ts.net:8443"
```

*Resultado esperado:* `ollama-agent` responde `401` sin token y `200` con `Authorization: Bearer`, `LiteLLM` y `Ollama` responden `200`, y `tailscale serve status` muestra `:443` → `:8765` y `:8443` → `:3080` sin Exit Node.

### Verificación de contratos verificados (`ollama-agent` ↔ `dashboard`)
- `POST /api/agents/jobs` (`202 Accepted`) y `DELETE /api/agents/jobs/{job_id}` devuelven `{"job": ...}` (`main.py` y `dashboard/src/lib/ollama.ts` alineados).
- `GET /api/models` expone los 6 alias `litellm:*` configurados en `DEFAULT_LITELLM_MODELS`.
- `GET /api/services` devuelve los 5 servicios allowlisted (`packetstream`, `earnapp`, `telemetry-watcher`, `dsh-web`, `ai-sync`).
- Guardar en `AgentRunsPanel.tsx` solo la URL base limpia `https://<nodo>.<tailnet>.ts.net:8443` (**sin** token en URL ni en `localStorage`).

---

## 3. Fase P2 pendiente — HP ProLiant (`AlmaLinux 9`)

1. Copiar `server/scripts/setup-remote-admin-almalinux.sh` al HP ProLiant desde PowerShell (`scp`).
2. Auditar en solo lectura: `sudo bash /tmp/setup-remote-admin-almalinux.sh --check-only`.
3. Aplicar endurecimiento con la IP Tailscale del móvil Android:
   ```bash
   sudo bash /tmp/setup-remote-admin-almalinux.sh --apply --phone-ip 100.x.x.x
   ```
4. Validar SSH (ED25519) y Cockpit HTTPS (`https://<ip-tailscale-hp>:9090`) desde datos móviles 4G/5G con Tailscale activo.
5. *(Opcional)* Desplegar un segundo perfil `ollama-agent` bajo **usuario sin privilegios** (nunca reutilizar `collector.py`, que corre como `root`).

---

## 4. Mitigación continua de riesgos

| Riesgo | Mitigación |
| :--- | :--- |
| **Token expuesto o desincronizado** | Rotar `OLLAMA_AGENT_TOKEN` en `.env`, `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\ollama-agent.token` y Chrome Android; reiniciar con `env -u OLLAMA_AGENT_TOKEN bash scripts/start-ollama-agent.sh`. |
| **Rate limits (`429`) en nube gratuita** | Mantener `dsh_runner.py` en **1 worker secuencial** (~40 RPM NIM compartidos; cuello **8K TPM** en Groq). |
| **Cold start en Render Free** | El primer `GET /api/health` tras 15 min inactivo tarda ~60 s; evitar reintentos agresivos. |
| **Contadores RX/TX (`docker.sock:ro`)** | No recrear `packetstream`/`earnapp` innecesariamente para preservar deltas en `watcher-state/state.json`. |
| **IP residencial de ingresos pasivos** | Mantener **Exit Node desactivado** en Tailscale para MystNodes (`localhost:4449`), PacketStream y EarnApp. |
| **Tag de modelo Ollama local** | Ambos tags (`qwen3:8b-8k` y `qwen3:8b-agent`) se han usado en pruebas; confirmar siempre `ollama list` / `/api/ps` antes de diagnósticos. |
