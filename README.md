# PulseF&O v8 — Option Seller Signals

Minimal, mobile-first dark UI for NSE F&O option sellers (`v8`).

## Files in this Repository (`pulsefno-v8.zip`)

* `index.html` — Single-file v8 dark mobile-first web app (Signals + 30D Results)
* `scanner.py` — Daily NSE F&O scanner generating `picks.json` and `history.json`
* `requirements.txt` — Python dependencies for GitHub Actions
* `.github/workflows/daily_scan.yml` — Automated Mon–Fri runs (09:00 IST & 15:45 IST)
* `README.md` — This upload guide

## Option A: Update an Existing Repo

Extract `pulsefno-v8.zip` and replace `index.html`, `scanner.py`, `requirements.txt`, and `.github/workflows/daily_scan.yml`.

## Option B: Create a Fresh Repo

1. Go to **GitHub → New repository** (public repo if you want free GitHub Pages).
2. Click **Add file → Upload files** and drag-and-drop:
   * `index.html`
   * `scanner.py`
   * `requirements.txt`
   * `README.md`
3. Click **Add file → Create new file**, type the exact filename `.github/workflows/daily_scan.yml`, paste its contents, and commit.
4. Go to **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**, then click **Save**.
5. Go to **Actions → PulseF&O v8 Daily NSE Scan → Run workflow** to generate your first live `picks.json` and `history.json`.
6. Go to **Settings → Pages → Build and deployment**, set **Source** to **Deploy from a branch** (`main` / `/ (root)`), and save.

## Notes

* **POP %** in `scanner.py` is a 20-trading-day log-distance estimate using realized 20D historical volatility (not live option-chain IV/delta).
* **30D Results** forward-tracks directional stock price moves from each daily scan date (within ±1.5% is treated as `Sideways · OK`). It is not an option P&L backtest.
