---
name: verify
description: How to build, launch, and drive this app end-to-end to observe a change working (frontend :3000, API :8001).
---

# Verify — Factory Inventory Management System

## Launch
```bash
# Backend (from server/) — uv-managed venv, Python >= 3.11
cd server && uv run python main.py &          # http://localhost:8001, docs at /docs
# Frontend (from client/)
cd client && npm run dev &                    # http://localhost:3000
```
`./scripts/start.sh` does the same and writes logs to `/tmp/inventory-{backend,frontend}.log`.
Data is in-memory: restart the backend after editing `server/data/*.json` or `server/main.py`.

## Drive the API
```bash
curl -s localhost:8001/api/demand | head -c 300
curl -s -X POST localhost:8001/api/restock-orders -H 'content-type: application/json' \
  -d '{"budget":50000,"items":[{"sku":"WDG-001","name":"Widget","quantity":10,"unit_cost":42.5,"lead_time_days":10}]}'
```

## Drive the GUI
Preferred: Playwright MCP (`mcp__playwright__*`) or the Chrome extension against `http://localhost:3000`.
Fallback that works without either: a throwaway Node script using the `playwright` npm package
driving the *installed* Chrome (`chromium.launch({ channel: 'chrome', headless: true })`).
Install with `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install playwright --ignore-scripts` in a scratch dir.
Useful selectors: `nav.nav-tabs a[href="/restocking"]`, `input[type=range]`, `button:has-text("Place Order")`,
`.card:has-text("Submitted Orders")`. Set the slider with
`el.value = v; el.dispatchEvent(new Event('input', {bubbles:true}))`. Switch locale via
`localStorage.setItem('app-locale','ja')` then reload.

## Flows worth driving
- Restocking: slider 0 -> empty state + disabled button; default 50000 -> table; Place Order -> 201 + banner; "View in Orders" -> Submitted Orders card; reload persists (until backend restart).
- Orders: Submitted Orders card sits above All Orders; lead time pill = max item lead time.
- Filters on Dashboard/Orders re-fetch with `warehouse/category/status/month` query params.

## Gotchas
- `/api/tasks` and `/api/purchase-orders` are called by the client but not implemented: expect 404s in the console. Pre-existing.
- On machines with Santa/Gatekeeper blocking unsigned downloaded binaries (uv-managed Python, npm esbuild, Playwright's Chromium): use Homebrew `python@3.12` + `uv venv --python /opt/homebrew/bin/python3.12`, Homebrew `esbuild` with `ESBUILD_BINARY_PATH=/opt/homebrew/bin/esbuild`, and installed Chrome via `channel: 'chrome'`.
- The sandboxed shell cannot reach localhost; run curl/Playwright outside the sandbox.
