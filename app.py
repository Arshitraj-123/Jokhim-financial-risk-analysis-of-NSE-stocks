from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import data
import risk

INK, LOSS, GOLD, GREY = "#14233B", "#A4243B", "#B7791F", "#7C8798"

st.set_page_config(page_title="Jokhim | NIFTY risk desk", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..100,500..800&display=swap');
.block-container{max-width:1120px;padding-top:3.5rem}
h1,h2,h3{font-family:'Archivo',sans-serif!important;font-stretch:80%;letter-spacing:0}
.mast{border-bottom:4px solid #14233B;padding-bottom:6px;margin-bottom:18px;display:flex;
 justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:8px}
.mast b{font:800 2.6rem/1 'Archivo',sans-serif;font-stretch:75%}
.mast span{color:#566073}
.verdict{font:500 1.65rem/1.4 'Archivo',sans-serif;font-stretch:90%;max-width:46rem;margin:22px 0}
.verdict em{font-style:normal;color:#A4243B;font-weight:800}
.ledger{width:100%;border-collapse:collapse;margin-bottom:20px}
.ledger td{border:0;border-bottom:1px solid #C5CCC3;padding:9px 4px;vertical-align:top}
.ledger td.n{font:700 1.3rem 'Archivo',sans-serif;text-align:right;white-space:nowrap;
 font-variant-numeric:tabular-nums}
.ledger small{display:block;color:#566073}
</style>""", unsafe_allow_html=True)
st.markdown('<div class="mast"><b>Jokhim</b><span>How much can this money lose? '
            'A risk desk for NSE stocks</span></div>', unsafe_allow_html=True)


def style(fig, height=340, **layout):
    fig.update_layout(height=height, margin=dict(l=65, r=10, t=30, b=45),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=INK), legend=dict(orientation="h", y=1.12), **layout)
    fig.update_xaxes(showgrid=False, linecolor=INK)
    fig.update_yaxes(gridcolor="#D3D9D0", zeroline=False)
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def ledger(rows):
    body = "".join(f"<tr><td>{a}<small>{c}</small></td><td class='n'>{b}</td></tr>"
                   for a, b, c in rows)
    st.markdown(f"<table class='ledger'>{body}</table>", unsafe_allow_html=True)


def rupees(x):
    """Indian digit grouping: 1234567 -> ₹12,34,567."""
    s = str(int(round(abs(x))))
    head, tail = s[:-3], s[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ("-" if x < 0 else "") + "₹" + ",".join(groups + [tail])


# ---------- choose what to analyse ----------
companies, scraped = data.constituents()
names = dict(zip(companies["Symbol"] + ".NS", companies["Company"]))

source = st.radio("Price data", ["Live from Yahoo Finance", "My own CSV file"], horizontal=True)
c1, c2, c3 = st.columns([3, 1, 1])
amount = c2.number_input("Money invested (₹)", 1000, 100_000_000, 100_000, 10_000)
level = c3.selectbox("Confidence level", [0.95, 0.99], format_func=lambda v: f"{v:.0%}")

market = None
if source == "Live from Yahoo Finance":
    defaults = [t for t in ["RELIANCE.NS", "HDFCBANK.NS", "INFY.NS"] if t in names]
    picked = c1.multiselect("Stocks (up to 6)", list(names), defaults,
                            format_func=names.get, max_selections=6)
    period = st.segmented_control("History", ["2y", "3y", "5y"], default="3y",
                                  format_func=lambda p: f"{p[0]} years") or "3y"
    if not scraped:
        st.caption("Company list scraping failed just now, so a short backup list is shown.")
    if not picked:
        st.info("Pick at least one stock to see its risk.")
        st.stop()
    try:
        prices = data.history(tuple(picked) + (data.INDEX,), period)
    except Exception as err:  # yfinance raises many different error types
        st.error(f"Could not get prices ({err}). Wait a minute and reload, or use a CSV file.")
        st.stop()
    missing = [names[t] for t in picked if t not in prices]
    if missing:
        st.warning("No price data for: " + ", ".join(missing))
    picked = [t for t in picked if t in prices]
    if data.INDEX in prices:
        market = data.INDEX
else:
    upload = c1.file_uploader("CSV: a Date column, then one price column per stock "
                              "(name the index column NIFTY)", type="csv")
    if upload is None:
        st.info("Upload a CSV file to continue.")
        st.stop()
    try:
        prices = pd.read_csv(upload, parse_dates=["Date"], index_col="Date").sort_index()
        prices = prices.apply(pd.to_numeric)
    except (ValueError, KeyError) as err:
        st.error(f"Could not read this file: {err}")
        st.stop()
    market = "NIFTY" if "NIFTY" in prices else None
    picked = [c for c in prices.columns if c != "NIFTY"][:6]
    names = {c: c for c in picked}

if not picked:
    st.error("There are no stock prices to analyse.")
    st.stop()

with st.expander("Portfolio mix and risk-free rate"):
    cols = st.columns(3)
    raw = [cols[i % 3].slider(names[t], 0, 100, 50, key=f"w_{t}") for i, t in enumerate(picked)]
    risk_free = st.number_input("Risk-free rate, % a year (used for Sharpe ratio)",
                                0.0, 15.0, 6.5, 0.25) / 100
if sum(raw) == 0:
    st.info("Give at least one stock a weight above zero.")
    st.stop()
weights = np.array(raw) / sum(raw)

columns = picked + ([market] if market else [])
returns = risk.daily_returns(prices[columns].dropna())
if len(returns) < 60:
    st.error("At least 61 days of prices shared by all columns are needed.")
    st.stop()
portfolio = returns[picked] @ weights  # weights held constant (rebalanced daily)
market_returns = returns[market] if market else None
s = risk.summary(portfolio, market_returns, risk_free, level)

st.markdown(
    f"<div class='verdict'>On {level:.0%} of days, this {rupees(amount)} portfolio lost less than "
    f"<em>{rupees(s['var'] * amount)}</em> in a day. On the remaining bad days, the average loss "
    f"was <em>{rupees(s['shortfall'] * amount)}</em>.</div>", unsafe_allow_html=True)
st.caption(f"Based on {len(returns)} trading days, {returns.index[0]:%d %b %Y} to "
           f"{returns.index[-1]:%d %b %Y}. Past behaviour, not a promise. Not investment advice.")

tabs = st.tabs(["Risk report", "Holdings", "Is the model right?", "What next?", "Live market",
                "Data and method"])

with tabs[0]:
    left, right = st.columns([2, 3], gap="large")
    with left:
        ledger([
            ("Yearly return", f"{s['annual_return']:.1%}", "Compounded, over this period"),
            ("Volatility", f"{s['volatility']:.1%}", "How widely returns swing in a year"),
            ("Worst fall", f"{s['max_drawdown']:.1%}", "Largest drop from a peak"),
            ("Sharpe ratio", f"{s['sharpe']:.2f}", "Extra return per unit of risk"),
            ("Beta", "n/a" if s["beta"] is None else f"{s['beta']:.2f}",
             "Movement compared with NIFTY (1 = same)"),
            ("VaR, normal model", f"{s['normal_var']:.2%}",
             f"Historical VaR is {s['var']:.2%}"),
        ])
    with right:
        fig = go.Figure()
        edges = dict(start=float(portfolio.min()), end=float(portfolio.max()),
                     size=float(portfolio.max() - portfolio.min()) / 70)
        fig.add_histogram(x=portfolio, xbins=edges, marker_color=GREY, name="All days")
        fig.add_histogram(x=portfolio[portfolio <= -s["var"]], xbins=edges,
                          marker_color=LOSS, name="Bad days")
        fig.add_vline(x=-s["var"], line_color=INK, line_dash="dash",
                      annotation_text="VaR limit")
        st.subheader("Every day's gain or loss")
        style(fig, barmode="overlay", xaxis_tickformat=".0%", yaxis_title="Number of days")
    st.subheader("Fall from the last peak")
    fig = go.Figure(go.Scatter(x=portfolio.index, y=risk.drawdown(portfolio), fill="tozeroy",
                               line=dict(color=LOSS, width=1), name="Drawdown"))
    style(fig, 240, yaxis_tickformat=".0%")

with tabs[1]:
    share = risk.risk_share(returns[picked], weights)
    labels = [names[t] for t in picked]
    st.subheader("Share of money against share of risk")
    fig = go.Figure()
    fig.add_bar(y=labels, x=weights, orientation="h", name="Money", marker_color=GREY)
    fig.add_bar(y=labels, x=share.values, orientation="h", name="Risk", marker_color=LOSS)
    style(fig, 120 + 60 * len(picked), barmode="group", xaxis_tickformat=".0%")
    table = pd.DataFrame(
        [risk.summary(returns[t], market_returns, risk_free, level) for t in picked], index=labels)
    show = table[["annual_return", "volatility", "var", "max_drawdown"]] * 100
    show.columns = ["Yearly return %", "Volatility %", "One-day VaR %", "Worst fall %"]
    st.dataframe(show.round(2), width="stretch")
    if len(picked) > 1:
        st.subheader("Do they move together?")
        corr = returns[picked].corr().to_numpy()
        fig = go.Figure(go.Heatmap(z=corr, x=labels, y=labels, zmin=-1, zmax=1,
                                   colorscale=[[0, GOLD], [0.5, "#F7F8F5"], [1, INK]],
                                   text=corr.round(2), texttemplate="%{text}"))
        style(fig, 380, yaxis_autorange="reversed")

with tabs[2]:
    bt = risk.backtest(portfolio, level)
    if len(bt) < 100:
        st.info("Backtesting needs about 350 days of prices. Choose a longer history.")
    else:
        count, expected = int(bt["breach"].sum()), len(bt) * (1 - level)
        p_value = risk.kupiec_p_value(count, len(bt), level)
        st.subheader(f"{count} days broke the limit; about {expected:.0f} were expected")
        st.write("Each day's limit uses only the 250 days before it. Kupiec test p-value: "
                 f"**{p_value:.3f}**. " + (
                     "This test does not reject the model." if p_value >= 0.05 else
                     "The breach count differs too much from expectation, so the model is doubtful."))
        fig = go.Figure()
        fig.add_bar(x=bt.index, y=bt["return"], marker_color=GREY, name="Daily return")
        fig.add_scatter(x=bt.index, y=bt["limit"], line_color=INK, name="VaR limit")
        hits = bt[bt["breach"]]
        fig.add_scatter(x=hits.index, y=hits["return"], mode="markers",
                        marker=dict(color=LOSS, size=8), name="Breach")
        style(fig, 400, yaxis_tickformat=".0%")

with tabs[3]:
    horizon = st.slider("Trading days ahead", 5, 250, 60, 5)
    value = risk.simulate(portfolio, horizon) * amount
    low, mid, high = np.percentile(value, [5, 50, 95], axis=0)
    day = np.arange(1, horizon + 1)
    st.subheader(f"5,000 possible paths over {horizon} days")
    fig = go.Figure()
    fig.add_scatter(x=day, y=high, line_width=0, showlegend=False)
    fig.add_scatter(x=day, y=low, fill="tonexty", line_width=0, name="9 in 10 paths",
                    fillcolor="rgba(183,121,31,0.25)")
    fig.add_scatter(x=day, y=mid, line_color=INK, name="Middle path")
    style(fig, yaxis_title="Portfolio value (₹)")
    ledger([
        ("Weak outcome", rupees(low[-1]), "Only 5% of paths end below this"),
        ("Middle outcome", rupees(mid[-1]), "Half the paths end below this"),
        ("Strong outcome", rupees(high[-1]), "Only 5% of paths end above this"),
        ("Chance of ending in loss", f"{(value[:, -1] < amount).mean():.0%}",
         "Share of paths below your starting money"),
    ])
    st.caption("Past days are re-drawn at random and independently, so long crisis streaks "
               "are under-represented.")

with tabs[4]:
    if source != "Live from Yahoo Finance":
        st.info("The live view works with Yahoo Finance data.")
    else:
        ticker = st.selectbox("Watch", [data.INDEX] + picked,
                              format_func=lambda t: names.get(t, "NIFTY 50 index"))

        @st.fragment(run_every=60)
        def live():
            try:
                price, previous, stamp, line = data.latest_quote(ticker)
            except Exception:  # network and rate-limit errors from yfinance
                st.warning("No live quote right now. It will retry in a minute.")
                return
            st.metric("Last traded", f"{price:,.2f}", f"{price / previous - 1:+.2%}")
            st.caption(f"Quote time {stamp:%d %b %Y, %H:%M}. Refreshes every 60 seconds. "
                       "May be delayed; shows the last session when the market is closed.")
            style(go.Figure(go.Scatter(x=line.index, y=line, line_color=INK, name="Price")), 300)

        live()

with tabs[5]:
    st.markdown(f"""
**Sources.** Prices: Yahoo Finance through the `yfinance` library (unofficial API).
Company list: [Wikipedia, NIFTY 50]({data.WIKI_URL}), scraped with BeautifulSoup.

**Method.** Daily simple returns. Historical VaR is a percentile of past returns. Expected
shortfall is the average of returns beyond VaR. Yearly figures use 252 trading days.
Portfolio weights are held constant.

**Limits.** History may not repeat. Today's index members are not the members of past years.
Taxes and trading costs are ignored.""")
    if source == "Live from Yahoo Finance":
        st.subheader("Scraped company list" if scraped else "Backup company list")
        st.dataframe(companies, hide_index=True, width="stretch")
    st.download_button("Download prices used (CSV)",
                       prices[columns].rename(columns={data.INDEX: "NIFTY"})
                       .rename_axis("Date").to_csv(), "prices.csv", "text/csv")
