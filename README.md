# Jokhim — NIFTY 50 Portfolio Risk Desk

**Live App:** [jokhim-risk-desk.streamlit.app](https://jokhim-risk-desk.streamlit.app/)

**Jokhim** is a Streamlit web application for analysing the downside risk of Indian NSE (NIFTY 50) stock portfolios using live market data, historical simulation, backtesting, and bootstrap forecasting.

> *"How much can this money lose? A risk desk for NSE stocks"*

---

## Features

### Inputs & Portfolio Controls
- **Data source:** Fetch live adjusted close prices from **Yahoo Finance** (`yfinance`) for up to **6** NIFTY 50 stocks over a **2, 3, or 5-year** window, or upload **your own CSV file** (`Date` column, one price column per stock, and an optional `NIFTY` column for market beta).
- **NIFTY 50 constituent list:** Scraped from [Wikipedia (NIFTY 50)](https://en.wikipedia.org/wiki/NIFTY_50) with BeautifulSoup and cached for 24 hours, with a built-in 10-stock backup list if scraping fails.
- **Portfolio settings:** Configure capital in INR (`₹1,000` to `₹10,00,00,000`), confidence level (`95%` or `99%`), per-stock allocation sliders (constant daily-rebalanced weights), and annual risk-free rate (default `6.5%`). Requires at least 61 shared price days (60 daily returns).

### Analysis Tabs
1. **Risk report** — Headline Historical Value at Risk (VaR) and Expected Shortfall in Indian Rupees (`₹`), summary ledger (compounded yearly return, annualized volatility, max drawdown, Sharpe ratio, beta vs. NIFTY, normal-model VaR vs. historical VaR), daily return distribution histogram with VaR cutoff, and historical drawdown curve.
2. **Holdings** — Capital weight vs. marginal variance risk contribution (`risk_share`), per-stock summary table (`Yearly return %`, `Volatility %`, `One-day VaR %`, `Worst fall %`), and pairwise return correlation heatmap.
3. **Is the model right?** — Rolling 250-day Historical VaR backtest (requires at least 100 backtest days / ~350 price days) with **Kupiec POF test** p-value and breach timeline chart.
4. **What next?** — 5,000-path bootstrap simulation over 5–250 trading days ahead (default 60) displaying the 5th/50th/95th percentile portfolio value band, expected rupee outcomes, and probability of ending in a loss.
5. **Live market** — Auto-refreshing (every 60 seconds) 1-minute intraday quote and price line for `^NSEI` (NIFTY 50) or any selected portfolio stock.
6. **Data and method** — Data sources, methodology notes, scraped/backup NIFTY 50 table, and a **Download prices used (CSV)** button for offline backups.

---

## Project Structure

```text
riskdesk/
├── .streamlit/
│   └── config.toml      # Light editorial theme and minimal toolbar config
├── app.py               # Streamlit UI, layout, tabs, and Plotly charts
├── data.py              # Wikipedia NIFTY 50 scraper and yfinance data loaders
├── risk.py              # VaR, Expected Shortfall, drawdown, beta, Kupiec backtest, bootstrap
├── requirements.txt     # Pinned Python dependencies
└── README.md            # Project documentation
```

---

## Tech Stack

- **UI & App Framework:** `streamlit`
- **Market Data & Scraping:** `yfinance`, `beautifulsoup4`, `requests`
- **Analytics & Numerics:** `pandas`, `numpy`, Python `statistics.NormalDist`
- **Visualisation:** `plotly`

---

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Deploy on Streamlit Community Cloud

Deployed at: **[https://jokhim-risk-desk.streamlit.app/](https://jokhim-risk-desk.streamlit.app/)**

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and click **Create app**.
2. Choose this repository (`Arshitraj-123/Jokhim-financial-risk-analysis-of-NSE-stocks`) and branch (`main`).
3. Set **Main file path** to `app.py`.
4. Under **Advanced settings**, select **Python 3.12** (or **3.13**) and click **Deploy**.

### Pre-demo Checklist
- Confirm prices load and the **Live market** tab displays a quote.
- Check the **Data and method** tab shows `"Scraped company list"` with ~50 NIFTY 50 rows.
- Because Yahoo Finance occasionally rate-limits cloud IPs, download a backup CSV using **Download prices used (CSV)** so you can switch to **My own CSV file** anytime.

---

## Methodology & Limitations
- Uses daily simple returns and 252 trading days per year; portfolio weights are assumed constant (daily rebalanced).
- Taxes, brokerage, and slippage are not included.
- Historical returns and today's NIFTY 50 constituents do not guarantee future performance.
- Bootstrap simulation resamples past daily returns independently, so prolonged multi-day crisis streaks may be under-represented.
- Educational / analytical tool only — not investment advice.
