# NSE Equity & MCX Option Seller's Scanner (v6)

- **Mobile-First Stock Autocomplete Search:** Custom touch-friendly dropdown prepopulates matching stock symbols, full company names, CMP, and 5-tier verdicts (**Extreme Bullish**, **Bullish**, **Neutral**, **Bearish**, **Extreme Bearish**) live as you type on mobile (iOS/Android) and desktop.
- **Automatic Daily 9:00 AM IST Scan:** `.github/workflows/daily_scan.yml` runs automatically every day at **9:00 AM IST** (`30 3 * * *` UTC) and commits refreshed data to `picks.json`.
- **Strict Two-Column Split Layout:** Left column displays **Bullish Only (Put Selling)**; Right column displays **Bearish Only (Call Selling)** — never mixed.
- **MCX Mini Commodities:** Tracks `GOLDM`, `SILVERM`, and `CRUDEOILM` alongside 100+ NSE F&O stocks.

## Update Your GitHub Repo
Extract all files flat into your repo root (overwriting previous files) and push:
```bash
git add -A
git commit -m "Upgrade to v6: mobile autocomplete search & daily 9 AM IST auto-scan"
git push origin main
```
