# NSE Equity & MCX Option Seller's Scanner (v5)

- **Dedicated Stock Verdict Search Bar:** Search any NSE stock or MCX commodity to immediately get its 5-tier verdict (**Extreme Bullish**, **Bullish**, **Neutral**, **Bearish**, **Extreme Bearish**) with signal meter, S/R levels, IV Rank proxy, and safe strikes.
- **Strict Two-Column Split Layout:** Left column displays **Bullish Only (Put Selling)**; Right column displays **Bearish Only (Call Selling)** — never mixed in card or table mode.
- **Institutional Option-Seller Criteria:** Ranks 100+ NSE F&O stocks on EMA stack + ADX(14) + Relative Strength vs Nifty 50 + HV Rank (IV Proxy) + Gap-Risk penalty + Anti-Exhaustion guardrail + PoP% + Live News Sentiment + NSE F&O Ban check.
- **Streamlined UI:** Removed `Run Live Scan` and `Simulate` controls for a fast, distraction-free trading workflow.
- **MCX Mini Commodities:** Tracks `GOLDM`, `SILVERM`, and `CRUDEOILM` with global benchmarks, news-buffered strikes, and dual-expiry rules (auto Next Month when ≤ 45 DTE).

## Update Your GitHub Repo
Extract flat into your repo root (overwriting v4 files) and push:
```bash
git add -A
git commit -m "Upgrade to v5: 2-column split, 5-tier stock search, option-seller scoring, removed simulate & live scan"
git push origin main
```
