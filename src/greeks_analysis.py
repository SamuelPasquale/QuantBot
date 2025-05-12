"""
greeks_analysis.py  ──────────────────────────────────────────────────────────
Pulls the nearest‑expiry option chain from Tradier (free brokerage API)
and returns a simple dealer‑exposure score:

    >>> from greeks_analysis import greeks_trade_score
    >>> greeks_trade_score("AAPL")
    {'sentiment': 0.78, 'size_mult': 1.2}

Sentiment ∈ [0,1]; size_mult ≥ 1 (1.0 = neutral, 1.2 = scale‑up).
"""

# ── Imports & setup ─────────────────────────────────────────────────────────
import os, requests, pandas as pd, datetime as dt

TRADIER_KEY = os.getenv("TRADIER_KEY", "")
BASE_URL    = "https://api.tradier.com/v1"
HEADERS     = {
    "Authorization": f"Bearer {TRADIER_KEY}",
    "Accept"       : "application/json",
}

# ── Helper #1  nearest expiry date ──────────────────────────────────────────
def _nearest_expiry(symbol: str) -> str | None:
    """
    Return YYYY‑MM‑DD (first expiry) or None on failure.
    """
    try:
        r = requests.get(
            f"{BASE_URL}/markets/options/expirations",
            params={"symbol": symbol},
            headers=HEADERS,
            timeout=6,
        )
        r.raise_for_status()
        dates = r.json()["expirations"]["date"]
        return dates[0] if dates else None
    except Exception as exc:
        print(f"[Greeks] Expiry lookup failed for {symbol}: {exc}")
        return None

# ── Helper #2  pull option chain ────────────────────────────────────────────
def _safe_tradier_chain(symbol: str) -> pd.DataFrame | None:
    """
    Returns DataFrame(strike, openInterest, type) for nearest expiry,
    or None if anything goes wrong.
    """
    if not TRADIER_KEY:
        print("[Greeks] TRADIER_KEY not set; skipping Greeks")
        return None

    expiry = _nearest_expiry(symbol)
    if not expiry:
        return None

    try:
        r = requests.get(
            f"{BASE_URL}/markets/options/chains",
            params={"symbol": symbol, "expiration": expiry, "greeks": "false"},
            headers=HEADERS,
            timeout=8,
        )
        r.raise_for_status()
        chain = r.json()["options"]["option"]
        rows = [
            {
                "strike"      : o["strike"],
                "openInterest": o["open_interest"],
                "type"        : "call" if o["option_type"] == "call" else "put",
            }
            for o in chain
        ]
        return pd.DataFrame(rows)
    except Exception as exc:
        ts = dt.datetime.utcnow().isoformat(timespec="seconds")
        print(f"[Greeks] {ts}  Tradier chain fetch failed: {exc}")
        return None

# ── Dealer‑exposure model ───────────────────────────────────────────────────
def _compute_dealer_exposure(df: pd.DataFrame | None) -> dict:
    if df is None or df.empty:
        return {"sentiment": 0.5, "size_mult": 1.0}

    call_oi = df[df.type == "call"].openInterest.sum()
    put_oi  = df[df.type == "put"].openInterest.sum()

    sentiment = 0.8 if call_oi > put_oi else 0.6
    size_mult = 1.2 if call_oi > 1.5 * put_oi else 1.0
    return {"sentiment": sentiment, "size_mult": size_mult}

# ── PUBLIC FUNCTION (imported by main.py) ───────────────────────────────────
def greeks_trade_score(ticker: str) -> dict:
    chain = _safe_tradier_chain(ticker)
    return _compute_dealer_exposure(chain)

# ── CLI test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(greeks_trade_score("AAPL"))
