# PulseF&O v8 — Live 30-Min NSE Option Seller Scanner

Clean, pure-black, mobile-first stock signal dashboard for option sellers.

## Included Files
* `index.html` — Signals & 30D Results UI (table view only, live auto-refresh, zero-overlap search)
* `scanner.py` — NSE F&O scanner producing `picks.json` and rolling 30D `history.json`
* `.github/workflows/daily_scan.yml` — Automated Mon–Fri runs (every 30 min, 09:00–15:45 IST)
* `requirements.txt` — Python dependencies

## Notes
* **30D Results** forward-tracks directional stock price moves from each daily scan date (within ±1.5% is treated as `Sideways · OK`). It uses a 15-day cooldown per stock so trending names don't repeat and skew results. It is not an option P&L backtest.
* **Live 30-Min Notes:** GitHub Actions scheduled crons can lag 5–20 minutes during peak `:00`/`:30` slots, and free `yfinance` NSE prices carry an ~15-minute delay. Tap the top timestamp anytime to refresh immediately.
