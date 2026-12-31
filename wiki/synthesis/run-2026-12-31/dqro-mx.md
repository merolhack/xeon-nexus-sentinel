---
type: synthesis
title: "2026-12-31 Run Backup — dqro.mx"
description: "Verified steps, OOM test fixes, commits, pre-push results, IONOS deploy, Notebook sync, and manual actions for dqro.mx"
tags: [backup, dqro-mx, 2026-12-31, adsense, ionos, oom-fix]
created: 2026-12-31
updated: 2026-12-31
---

# 2026-12-31 Run Backup — `dqro.mx`

- **Repository:** `merolhack/dqro.mx` (`main`)
- **Production URL:** `https://dqro.mx`
- **Notebook UUID:** `542e548d-7cdb-4abd-8fdd-1f7f33b70aa0` (`dqro-mx-directorio-quer-taro`)

## Steps Completed
1. **P0.1 Broken Website Archival:** Ran `crawl_business_websites_phase_b.py --base-url https://dqro.mx --status-filter broken --archive-broken --max-items 50` (dry-run → live). Reversibly archived the last broken website (`Stemmer Imaging`, post ID `31979`), lowering **`with_website_broken` from `1` → `0`**.
2. **Live Telemetry & Readiness Refresh:**
   - `telemetry_baseline_manager.py --base-url https://dqro.mx`: health `ok`, DB `0.13 ms`, `32,801` published listings, `5,001` active websites, `43` parking, **`0` broken**, `958` with opening hours, **`60` live `/noticias/` posts** (exceeds `>= 50` threshold), `ads.txt` HTTP `200`.
   - `check_sites_readiness.py`: confirmed live `with_website_broken / with_website_parking = 0 / 43`, `dqro.mx` HTTP `200`, TTFB `399 ms`, Score `100/100`.
3. **CI Failure Diagnosis (`52978754139`):** Single failure in `Periodic Health & Uptime Audit` (`2026-12-31T14:07Z`) is `PressVitals FAIL: php_version` (`PHP 8.3.38` EOL on `2026-12-31`).
4. **Pre-Push OOM Root Cause & Permanent Fix:** `imports/email-debugger.log` grew to ~77–81 MB, exhausting PHP CLI's 128 MB `memory_limit` in full-file `file_get_contents()` calls. Replaced with bounded 512 KB tail reads (`fopen` + `fseek` + `stream_get_contents`) across 10 call sites (zero test weakening, zero `--no-verify`):
   - `test-replies-runner.php`, `test-subscriptions-runner.php`, `test-deals-runner.php`, `test-qr-alerts-runner.php`
   - `test-emails-runner.php`, `test-rfq-runner.php`, `test-affiliates-runner.php`, `test-billing-runner.php`, `test-bookings-runner.php`, and inline Template L check in `tests/compliance-verifier.test.js`.

## Commits, Push & Deploy
- **`ab29d40`** — `ops(dqro,wiki): archive last broken web (0/43), refresh telemetry baseline, update registry index`
- **`5478f22`** — `fix(tests): read bounded 512KB tail of email-debugger.log in 4 CLI runners to prevent 128MB OOM`
- **`87097ce`** — `fix(tests): guard remaining 6 email-debugger.log reads with bounded 512KB tail`
- **Push:** `656258a..87097ce main -> main` through full `.githooks/pre-push` (**312/312 Node tests PASS**, **809 passed / 21 skipped / 0 failed Playwright E2E BDD**, PHP 8.3 lint PASS, Mobile+Desktop Perf Gate PASS).
- **Deploy Workflow (`53005470275`):** `Deploy → IONOS Plus (Producción dqro.mx)` — **3/3 jobs PASS**:
  - `Pre-Deploy Gate (PHP Lint + Config)`: PASS (17s)
  - `Atomic SFTP Deploy → IONOS`: PASS (2m57s)
  - `Post-Deploy SSH — WP-CLI + Smoke Test` + `Health API Deep Check`: PASS (41s)
- **Live HTTP Verification:** `/` `200`, `/ads.txt` `200`, `/wp-json/dqro/v1/health` `200`.
- **Pre-existing dirty files preserved untouched:** `reports/screenshots/*` (5 files) and `imports/*.json` (5 files incl. `search-index.json`).

## Notebook Sync Verification (Windows `node.exe`)
- **UPLOADED & VERIFIED:** `80` Wiki files, `812,261` chars, SHA-256 `2b4828e364b1...` (previous snapshot `13e7919d-eb7a-412b-989a-fdf6f427bc0f` removed).

## Skipped / Manual Actions
- **IONOS PHP `8.3.38` EOL upgrade:** Manual upgrade required in IONOS Cloud MX hosting panel to clear CI run `52978754139`.
- **AdSense Attempt 4:** SKIPPED (hard exclusion; local GSC/AdSense JSONs remain from `2026-12-15`, so `check_adsense_readiness_delta.py` still outputs `WAIT (0/4)` until API credentials are refreshed).

---
*Back to:* [2026-12-31 Common Index](README.md) | [LLM Wiki Index](../../index.md)
