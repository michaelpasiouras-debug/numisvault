# CoinBids (numisvault)

Live site: https://www.coinbids.eu · Health check: https://www.coinbids.eu/health

Flask backend plus a single-page frontend for coin collectors: collection
management, price research (MA-Shops), catalogue specifications (Supabase /
Numista), metal value and fair-price checks.

## Deployment (Render, service `numisvault-backend`)

- Auto-deploys every commit on `main`.
- Build: `pip install -r requirements_numisvault.txt && pip install gunicorn`
- Start: `gunicorn numisvault_backend:app` (loads `gunicorn.conf.py` from the root)
- The backend serves the pages and icons from the repository root, so
  application files must stay in the root folder.

## Layout

| Where | What |
|---|---|
| root | application code (`numisvault_backend.py`, `index.html`, `coin_identity_resolver.py`, `auction_*.py`, …), data (`*.json`, `*.csv`), public pages and icons, tests (`test_*.py`, `test_*.js`) |
| `.github/workflows/` | CI: offline audit on every push, live smoke test, scheduled live market QA |
| `docs/` | handoffs, changelogs, deployment notes, older README |
| `scripts/old_fixes/` | one-off `apply_*.py` patch scripts kept for history; not used by the app or CI |

## Local run

```
pip install -r requirements_numisvault.txt
export NUMISTA_API_KEY=...        # PowerShell: $env:NUMISTA_API_KEY="..."
python numisvault_backend.py      # http://127.0.0.1:8765/
```

## Rules

- Prefer a clear "no reliable result" over a confident wrong one; never invent prices, specs or auction records.
- API keys live only in the backend environment, never in HTML or in the repository.
