---
type: guide
title: "Guía de Enrolamiento Tailscale para HP ProLiant ML150 G6 (AlmaLinux 9)"
description: "Procedimiento reproducible y rollback para unir el servidor HP ProLiant al tailnet privado sin abrir puertos públicos"
tags: [tailscale, almalinux9, hp-proliant, guide, rollback, security]
created: 2026-12-02
updated: 2026-12-02
---

# Guía de Enrolamiento Tailscale — HP ProLiant ML150 G6 (`hp-proliant-ml150-g6`)

> **Estado actual:** `BLOCKED_PENDING_HARDWARE` (véase [hp-server-node.md](../entities/hp-server-node.md#6-estado-de-enrolamiento-2026-12-02--bloqueado)). Ejecutar esta guía únicamente cuando el servidor esté encendido y con acceso SSH LAN verificado.

## 1. Prerrequisitos y Reglas de Seguridad

- No abrir puertos públicos ni modificar `firewalld` sin aprobación explícita.
- No almacenar authkeys ni tokens en archivos rastreados por Git.

## 2. Procedimiento Reproducible

1. **Auditoría previa (sin cambios):**
   ```bash
   bash server/scripts/setup-remote-admin-almalinux.sh --check-only
   ```
2. **Instalar y activar Tailscale en AlmaLinux 9:**
   ```bash
   sudo dnf config-manager --add-repo https://pkgs.tailscale.com/stable/rhel/9/tailscale.repo
   sudo dnf install -y tailscale
   sudo systemctl enable --now tailscaled
   sudo tailscale up --hostname=hp-proliant-ml150-g6
   ```
3. **Exponer `ollama-agent` solo dentro del tailnet (si corre en el nodo):**
   ```bash
   sudo tailscale serve --bg --https=443 http://127.0.0.1:8765
   ```
4. **Validación bidireccional (`<= 5s`):**
   ```bash
   tailscale status
   tailscale ping --c 3 freelance-work
   curl --max-time 5 -I https://hp-proliant-ml150-g6.<tailnet>.ts.net/api/models
   ```

## 3. Rollback

Si el nodo no enruta correctamente o se requiere aislarlo de inmediato:

```bash
sudo tailscale serve reset
sudo tailscale down
```
