"""
bs_metrics.py
───────────────────────────────────────────────────────────────────────────────
Compute Black-Scholes greeks, implied vol, and expected‐move metrics.
Dependencies: py_vollib.black_scholes, scipy.stats.norm
"""

import math
from datetime import datetime, timedelta
from scipy.stats import norm
from py_vollib.black_scholes import black_scholes
from py_vollib.black_scholes.implied_volatility import implied_volatility as iv_func

# ── Black-Scholes core ───────────────────────────────────────────────────────
def bs_price(flag: str, S: float, K: float, t: float, r: float, sigma: float) -> float:
    """Return theoretical call/put price."""
    return black_scholes(flag, S, K, t, r, sigma)

def bs_implied_vol(flag: str, price: float, S: float, K: float, t: float, r: float) -> float:
    """
    Solve for implied vol given market price.
    flag: 'c' or 'p'
    """
    return iv_func(price, S, K, t, r, 0.0001)

# ── Greeks via analytical formulas ───────────────────────────────────────────
def bs_delta(flag: str, S: float, K: float, t: float, r: float, sigma: float) -> float:
    """Delta of a call or put."""
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * t) / (sigma * math.sqrt(t))
    return norm.cdf(d1) if flag == 'c' else norm.cdf(d1) - 1

def bs_gamma(S: float, K: float, t: float, r: float, sigma: float) -> float:
    """Gamma (same for calls and puts)."""
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * t) / (sigma * math.sqrt(t))
    return norm.pdf(d1) / (S * sigma * math.sqrt(t))

def bs_vega(S: float, K: float, t: float, r: float, sigma: float) -> float:
    """Vega per 1% vol move."""
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * t) / (sigma * math.sqrt(t))
    return S * norm.pdf(d1) * math.sqrt(t) / 100

# ── Expected move ────────────────────────────────────────────────────────────
def expected_move_1day(S: float, sigma: float) -> float:
    """
    Approximate 1-day expected move = S * sigma * sqrt(1/252).
    """
    return S * sigma * math.sqrt(1/252)

# ── Convenience: time to expiry ───────────────────────────────────────────────
def days_to_expiry(expiry_date: str) -> float:
    """
    Given expiry in 'YYYY-MM-DD', return t in years (actual/252).
    """
    e = datetime.fromisoformat(expiry_date)
    now = datetime.utcnow()
    delta = max((e - now).days, 0)
    return delta / 252

# ── Example test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    S, K = 100, 100
    t = days_to_expiry((datetime.utcnow() + timedelta(days=7)).date().isoformat())
    r = 0.01
    sigma = 0.2
    print("BS call price   ", bs_price('c', S, K, t, r, sigma))
    print("BS delta        ", bs_delta('c', S, K, t, r, sigma))
    print("Expected 1-d mv", expected_move_1day(S, sigma))
