# src/vol_edge.py
"""
Compute a volatility edge multiplier by comparing
1-day implied vol (from BS) vs realized vol.
Returns a factor ∈ [0.9, 1.3] to scale up/down position size.
"""

import os
from datetime import timedelta, datetime
import numpy as np
import pandas as pd
import requests

from bs_metrics import bs_implied_vol, days_to_expiry, expected_move_1day

# Tradier endpoints & headers
TRADIER_KEY = os.getenv("TRADIER_KEY", "")
BASE_EXP    = "https://api.tradier.com/v1/markets/options/expirations"
BASE_CHAIN  = "https://api.tradier.com/v1/markets/options/chains"
HEADERS     = {
    "Authorization": f"Bearer {TRADIER_KEY}",
    "Accept"       : "application/json",
}

def _fetch_atm_option_price(symbol: str):
    """Grab mid‐price and IV of the ATM call for the nearest expiry."""
    # 1) get nearest expiry
    r = requests.get(BASE_EXP, params={"symbol": symbol}, headers=HEADERS, timeout=6)
    r.raise_for_status()
    exp = r.json()["expirations"]["date"][0]

    # 2) fetch chain with greeks
    r2 = requests.get(
        BASE_CHAIN,
        params={"symbol": symbol, "expiration": exp, "greeks": "true"},
        headers=HEADERS,
        timeout=6,
    )
    r2.raise_for_status()
    opts = r2.json()["options"]["option"]

    # 3) build DataFrame, pick ATM call
    df = pd.DataFrame(opts)
    df["mid"]  = (df["bid"] + df["ask"]) / 2
    df["dist"] = (df["strike"] - df["underlying_price"]).abs()
    atm = df[df.option_type=="call"].sort_values("dist").iloc[0]

    return atm.mid, atm.underlying_price, atm.strike, exp, atm.implied_vol

def vol_edge_mult(symbol: str) -> float:
    """
    Compute edge = realized σₙ / implied σ₁
    and return 1/edge clipped to [0.9, 1.3].
    """
    if not TRADIER_KEY:
        return 1.0

    try:
        # get mid price, spot, strike, expiry, implied vol
        price, S, K, exp, iv = _fetch_atm_option_price(symbol)

        # time to expiry in years
        t = days_to_expiry(exp)

        # realized vol from Alpaca daily bars (20-day history)
        from alpaca_trade_api import REST
        api = REST(os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET"),
                   "https://paper-api.alpaca.markets")
        bars = api.get_barset(symbol, "day", limit=21).df[symbol]["close"]
        rv = bars.pct_change().dropna().std() * np.sqrt(252)

        # edge multiplier
        edge = rv / iv
        mult = 1 / edge if edge != 0 else 1.0
        return max(0.9, min(1.3, mult))

    except Exception:
        return 1.0
