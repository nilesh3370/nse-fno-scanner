# PulseF&O v7 Pro — NSE Equity & MCX Quantitative Option Screener

A zero-backend, shareable fintech web app hosted free on **Vercel / Cloudflare Pages / GitHub Pages**, automatically refreshed every day at **9:00 AM IST** via GitHub Actions.

## What's New in v7 Pro
- **Market Pulse Hero Strip:** Live Nifty 50, India VIX & Volatility Regime, F&O Market Breadth (>50 EMA), NSE F&O Ban Count, and Sector Leadership.
- **Interactive 90-Day TradingView Charts (v5):** Pinch-to-zoom, pan, OHLC crosshair readout, and live toggles for `20 EMA`, `50 EMA`, `S1/R1`, and `1-Sigma Strike`.
- **Interactive Payoff & Risk-Reward Simulator:** Drag Short Strike, Hedge Width, Net Credit, and Lot Size to visualize expiry payoff curves, Breakeven, Max Profit/Risk, and Model PoP %.
- **NSE F&O Sector Heatmap:** Finviz-style sector grouping across the full scanned F&O universe—tap any tile to analyze it.
- **Saved Watchlist & Virtual Setup Tracker (`localStorage`):** Star stocks and track virtual spreads against each morning's 9:00 AM IST scan (`SAFE` vs `NEAR STRIKE` vs `BREACHED`).
- **Transparent Scan Scorecard (`history.json`):** Rolling 15-session accuracy ledger automatically graded every morning by `scanner.py`.
- **Viral Sharing Built In:** Deep-link URLs (`?stock=INFY`) + native 1200×675 PNG Snapshot Card generator for 1-tap WhatsApp/Telegram sharing.
- **Installable Mobile PWA + Dark/Light Mode:** Includes `manifest.json`, `sw.js`, `icon.svg`, and sticky mobile bottom navigation.

## Deploy to Vercel / Cloudflare Pages (Free)
1. Extract all files from `nse-fno-scanner-v7.zip` directly into your GitHub repository root (overwriting older files).
2. Commit and push to `main`:
   ```bash
   git add -A
   git commit -m "Upgrade to PulseF&O v7 Pro"
   git push origin main
   ```
3. Import the repo in **Vercel** (Framework: `Other`, Root: `./`) or **Cloudflare Pages** (Build command: `exit 0`). `vercel.json` automatically prevents CDN caching of `picks.json` and `history.json`.
