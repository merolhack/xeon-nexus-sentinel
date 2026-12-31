---
type: synthesis
title: "2026-12-31 Run Backup — cadensa-web"
description: "Verified Vitest suite, live Cloudflare Pages routes, CI runs, Notebook sync, and manual UAT blockers for cadensa-web"
tags: [backup, cadensa-web, 2026-12-31, cloudflare-pages, uat]
created: 2026-12-31
updated: 2026-12-31
---

# 2026-12-31 Run Backup — `cadensa-web`

- **Repository:** `merolhack/cadensa-web` (`main`, HEAD `f7cdc04`)
- **Production URL:** `https://cadensa-web.pages.dev/`
- **Notebook UUID:** `015dcad0-c2a3-4512-97eb-59ac4293d8c0` (`cadensa-fluidez-y-terapia-del`)

## Steps Completed & Checks
- **GitHub Actions:** `5/5` recent workflows `success` (incl. `CI & Deploy to Cloudflare Pages` `52991418248` and `Cadensa CI` `52991418329`).
- **Vitest Unit Suite (`npm test -- --run`):** **97/97 test files, 466/466 tests PASS** (non-zero shell exit caused solely by React `act(...)` stderr warnings).
- **Live HTTP Verification (`curl.exe`):** `/` `200`, `/ads.txt` `200`, `/sitemap.xml` `200`, `/techniques/easy-onset` `200`, `/privacy` `200`, `/terms` `200` (**6/6 HTTP 200**).
- **Files changed / commit / push:** None needed; pre-existing `reports/deep_telemetry_and_server_audit.json` and 10 untracked `wiki/raw/comfyui/history/2026-12-2*.md` files preserved untouched.

## Notebook Sync Verification (Windows `node.exe`)
- **IN SYNC (SHA-256 match):** `88` Wiki files, `541,757` chars, SHA-256 `713df9689667...`.

## Skipped / Manual Actions
- BrowserStack Live 4-item UAT / physical iPhone Safari `Range 206` & Android `360px` verification — requires manual device or trial account.
- Custom TLD purchase & AdSense submission (`*.pages.dev` blocked) — **excluded**.
- Human SLP clinical sign-off — manual.

---
*Back to:* [2026-12-31 Common Index](README.md) | [LLM Wiki Index](../../index.md)
