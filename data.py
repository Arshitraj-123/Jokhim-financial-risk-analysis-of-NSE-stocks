"""Data sources: BeautifulSoup scraping and the Yahoo Finance API (via yfinance)."""
import pandas as pd
import requests
import streamlit as st
import yfinance as yf
from bs4 import BeautifulSoup

WIKI_URL = "https://en.wikipedia.org/wiki/NIFTY_50"
INDEX = "^NSEI"
HEADERS = {"User-Agent": "RiskDesk-student-project/1.0"}

# Used only if scraping fails; the app tells the viewer when this happens.
BACKUP = [
    ("Reliance Industries", "RELIANCE", "Energy"),
    ("HDFC Bank", "HDFCBANK", "Financial Services"),
    ("ICICI Bank", "ICICIBANK", "Financial Services"),
    ("Infosys", "INFY", "Information Technology"),
    ("Tata Consultancy Services", "TCS", "Information Technology"),
    ("ITC", "ITC", "Consumer Goods"),
    ("Larsen & Toubro", "LT", "Construction"),
    ("State Bank of India", "SBIN", "Financial Services"),
    ("Bharti Airtel", "BHARTIARTL", "Telecommunication"),
    ("Sun Pharma", "SUNPHARMA", "Healthcare"),
]


def parse_constituents(html):
    """Find the table that has 'Company' and 'Symbol' columns and about 50 rows."""
    soup = BeautifulSoup(html, "html.parser")
    for table in soup.find_all("table", class_="wikitable"):
        rows = table.find_all("tr")
        if not rows:
            continue
        head = [c.get_text(" ", strip=True).lower() for c in rows[0].find_all(["th", "td"])]
        name = next((i for i, h in enumerate(head) if h.startswith("company")), None)
        symbol = next((i for i, h in enumerate(head) if h.startswith("symbol")), None)
        sector = next((i for i, h in enumerate(head) if h.startswith("sector")), None)
        if name is None or symbol is None:
            continue
        found = []
        for row in rows[1:]:
            cells = [c.get_text(" ", strip=True) for c in row.find_all(["th", "td"])]
            if len(cells) == len(head):
                code = cells[symbol].replace("NSE:", "").replace(".NS", "").strip()
                found.append((cells[name], code, cells[sector] if sector is not None else ""))
        if len(found) >= 45:
            return pd.DataFrame(found, columns=["Company", "Symbol", "Sector"])
    raise ValueError("Constituents table not found")


@st.cache_data(ttl=86400, show_spinner=False)
def scrape_constituents():
    page = requests.get(WIKI_URL, headers=HEADERS, timeout=15)
    page.raise_for_status()
    return parse_constituents(page.text)


def constituents():
    try:
        return scrape_constituents(), True
    except (requests.RequestException, ValueError):
        return pd.DataFrame(BACKUP, columns=["Company", "Symbol", "Sector"]), False


@st.cache_data(ttl=900, show_spinner="Fetching price history...")
def history(tickers, period):
    raw = yf.download(list(tickers), period=period, auto_adjust=True, progress=False)
    if raw.empty:
        raise ValueError("Yahoo Finance returned no data")  # errors are not cached
    close = raw["Close"].dropna(axis=1, how="all")
    return close


@st.cache_data(ttl=55, show_spinner=False)
def latest_quote(ticker):
    t = yf.Ticker(ticker)
    minute = t.history(period="1d", interval="1m").dropna(subset=["Close"])
    daily = t.history(period="7d", interval="1d").dropna(subset=["Close"])
    if minute.empty or daily.empty:
        raise ValueError("No quote")
    stamp = minute.index[-1]
    previous = daily[daily.index.date < stamp.date()]["Close"].iloc[-1]
    return float(minute["Close"].iloc[-1]), float(previous), stamp, minute["Close"]
