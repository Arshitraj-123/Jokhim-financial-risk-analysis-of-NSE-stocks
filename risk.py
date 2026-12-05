"""Risk calculations. Losses are reported as positive fractions (0.02 = 2% loss)."""
from statistics import NormalDist

import numpy as np
import pandas as pd

DAYS = 252  # trading days in a year


def daily_returns(prices):
    return prices.pct_change(fill_method=None).dropna()


def hist_var(r, level):
    """Loss that was exceeded on only (1 - level) of past days."""
    return float(-np.quantile(r, 1 - level))


def normal_var(r, level):
    """Same question, assuming returns follow a normal distribution."""
    return float(-(r.mean() + NormalDist().inv_cdf(1 - level) * r.std()))


def expected_shortfall(r, level):
    """Average loss on the days that were worse than VaR."""
    return float(-r[r <= -hist_var(r, level)].mean())


def drawdown(r):
    wealth = (1 + r).cumprod()
    peak = wealth.cummax().clip(lower=1)  # starting money counts as a peak
    return wealth / peak - 1


def summary(r, market, risk_free, level):
    annual_return = float((1 + r).prod() ** (DAYS / len(r)) - 1)
    volatility = float(r.std() * np.sqrt(DAYS))
    sharpe = float((r.mean() * DAYS - risk_free) / volatility)
    beta = None
    if market is not None:
        beta = float(r.cov(market) / market.var())
    return {
        "annual_return": annual_return,
        "volatility": volatility,
        "sharpe": sharpe,
        "beta": beta,
        "var": hist_var(r, level),
        "normal_var": normal_var(r, level),
        "shortfall": expected_shortfall(r, level),
        "max_drawdown": float(drawdown(r).min()),
    }


def risk_share(returns, weights):
    """Each holding's share of total portfolio variance (shares add up to 1)."""
    cov = returns.cov().to_numpy()
    w = np.asarray(weights)
    return pd.Series(w * (cov @ w) / (w @ cov @ w), index=returns.columns)


def backtest(r, level, window=250):
    """Predict each day's VaR from the previous `window` days only."""
    limit = r.rolling(window).quantile(1 - level).shift(1)
    out = pd.DataFrame({"return": r, "limit": limit}).dropna()
    out["breach"] = out["return"] < out["limit"]
    return out


def kupiec_p_value(breaches, n, level):
    """Kupiec test: is the number of breaches consistent with the VaR level?"""
    p = 1 - level
    observed = breaches / n

    def log_likelihood(q):
        a = (n - breaches) * np.log(1 - q) if n > breaches else 0.0
        b = breaches * np.log(q) if breaches else 0.0
        return a + b

    stat = max(-2 * (log_likelihood(p) - log_likelihood(observed)), 0.0)
    return float(2 * (1 - NormalDist().cdf(np.sqrt(stat))))


def simulate(r, days, paths=5000, seed=7):
    """Bootstrap: build possible futures by re-drawing actual past days."""
    rng = np.random.default_rng(seed)
    draws = rng.choice(r.to_numpy(), size=(paths, days), replace=True)
    return np.cumprod(1 + draws, axis=1)
