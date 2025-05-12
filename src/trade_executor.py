"""
trade_executor.py
──────────────────────────────────────────────────────────────────────────────
• Submits live bracket orders through Alpaca **or** logs simulated orders
  if API keys are absent.
• Automatically records every order in trade_log.csv via trade_logger.py
"""

import os, datetime as dt

try:
    import alpaca_trade_api as tradeapi
except ImportError:                                  # allows install‑free dev
    tradeapi = None

from trade_logger import log_order

# ── Alpaca configuration ────────────────────────────────────────────────────
API_KEY    = os.getenv("ALPACA_KEY", "")
API_SECRET = os.getenv("ALPACA_SECRET", "")
BASE_URL   = "https://paper-api.alpaca.markets"      # change to live URL when ready

if tradeapi and API_KEY and API_SECRET:
    api = tradeapi.REST(API_KEY, API_SECRET, BASE_URL, api_version="v2")
else:
    api = None   # SIM‑mode fallback


# ── Public helper -----------------------------------------------------------
def place_trade(ticker: str, qty: int,
                entry_price: float, stop_price: float, tp_price: float) -> str | None:
    """
    Submit a buy‑limit *bracket* order (entry + TP + SL).
    ▸ Returns Alpaca order_id (live) or SIM‑id (string).
    ▸ Logs every order via trade_logger.log_order().
    """
    if qty <= 0:
        print("[Executor] Qty is zero; order skipped.")
        return None

    # ------------------------------------------------------------------ SIM
    if not api:
        oid = f"SIM-{dt.datetime.utcnow().strftime('%H%M%S')}"
        print(f"[SIM] {ticker} {qty}@{entry_price:.2f}  TP:{tp_price:.2f}  SL:{stop_price:.2f}")
        log_order(ticker, qty, entry_price, stop_price, tp_price, oid, side="buy")
        return oid

    # ---------------------------------------------------------------- LIVE
    try:
        # Alpaca UI only shows bracket prices if we pass them as strings.
        entry_str = f"{entry_price:.2f}"
        stop_str  = f"{stop_price:.2f}"
        tp_str    = f"{tp_price:.2f}"

        order = api.submit_order(
            symbol=ticker,
            qty=qty,
            side="buy",
            type="limit",
            time_in_force="day",
            limit_price=entry_str,
            order_class="bracket",
            stop_loss={"stop_price": stop_str},       # add "limit_price": stop_str for stop‑limit
            take_profit={"limit_price": tp_str},
        )
        print(f"[LIVE] Submitted order {order.id}")
        log_order(ticker, qty, entry_price, stop_price, tp_price, order.id, side="buy")
        return order.id

    except Exception as exc:
        print(f"[LIVE] Order submission failed: {exc}")
        return None


# ── Utility: flatten all open positions (manual emergency) ------------------
def flatten_all():
    """
    Liquidate all positions and cancel open orders (live account only).
    """
    if not api:
        print("[SIM] flatten_all() → no live connection.")
        return
    api.close_all_positions(cancel_orders=True)
    print("[LIVE] All positions closed; open orders cancelled.")


# ── Quick CLI test ----------------------------------------------------------
if __name__ == "__main__":
    # Example standalone test in SIM mode
    place_trade("AAPL", 10, entry_price=100.0, stop_price=99.0, tp_price=102.0)
