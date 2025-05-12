"""
position_sizer.py
───────────────────────────────────────────────────────────────────────────────
Calculate position sizes under:
  • 1% daily risk budget
  • 0.5% max risk per trade
  • Greeks‐derived size_mult
  • Black-Scholes “vol‐edge” multiplier
"""

from datetime import date
from vol_edge import vol_edge_mult

# ── Configuration ─────────────────────────────────────────────────────────────
DAILY_BUDGET_FRAC   = 0.01    # 1% of NAV per day
TRADE_RISK_FRAC_MAX = 0.005   # 0.5% of NAV per trade

# ── In-memory state for budget tracking ───────────────────────────────────────
_budget_cache = {
    "day": None,     # date of last reset
    "used": 0.0,     # dollars of risk used today
}

def _reset_budget_if_new_day(nav: float) -> None:
    """Reset daily budget if the calendar day has rolled over."""
    today = date.today()
    if _budget_cache["day"] != today:
        _budget_cache["day"]  = today
        _budget_cache["used"] = 0.0

def calculate_position_size(
    nav: float,
    entry: float,
    stop: float,
    ticker: str,
    size_mult: float = 1.0
) -> tuple[int, float, float]:
    """
    Compute number of shares/contracts to buy.

    Parameters:
    ─ nav        : current account equity (dollars)
    ─ entry      : entry price
    ─ stop       : stop-loss price
    ─ ticker     : symbol, for vol‐edge fetch
    ─ size_mult  : multiplier from Greeks (>=1.0)

    Returns:
    ─ size       : integer share count (0 if no capacity)
    ─ risk_used  : dollars of risk allocated (size * |entry - stop|)
    ─ budget_left: remaining daily budget in dollars
    """
    _reset_budget_if_new_day(nav)

    # total daily budget left
    total_budget = DAILY_BUDGET_FRAC * nav
    budget_left  = total_budget - _budget_cache["used"]
    if budget_left <= 0 or entry == stop:
        return 0, 0.0, 0.0

    # base per-trade risk cap
    max_trade_risk = TRADE_RISK_FRAC_MAX * nav

    # incorporate BS vol-edge multiplier
    try:
        ve = vol_edge_mult(ticker)
    except Exception:
        ve = 1.0

    # effective size multiplier
    effective_mult = size_mult * ve

    # dollars allocated to this trade
    risk_alloc = min(max_trade_risk, budget_left) * effective_mult
    risk_alloc = min(risk_alloc, budget_left)

    # compute position size
    stop_dist = abs(entry - stop)
    size = int(risk_alloc / stop_dist)
    realized_risk = size * stop_dist

    # update daily usage
    _budget_cache["used"] += realized_risk

    # return size, risk used, and updated budget left
    return size, realized_risk, total_budget - _budget_cache["used"]
