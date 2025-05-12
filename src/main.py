"""
src/main.py
───────────────────────────────────────────────────────────────────────────────
Orchestrator: fetch tickers, poll and update fills, score with Greeks & vol‐edge,
size positions, and submit bracket orders via Alpaca (SIM if no API keys present).
"""

import sys
import pathlib
import datetime as dt
import threading

# allow imports from src/ when running as script
sys.path.append(str(pathlib.Path(__file__).resolve().parent))

from data_loader import fetch_premarket_data
from greeks_analysis import greeks_trade_score
from position_sizer import calculate_position_size
from trade_executor import place_trade
import fill_monitor

# ── Strategy parameters ──────────────────────────────────────────────────────
NAV   = 10_000           # account equity in USD
ENTRY = 100.0            # example entry price
STOP  =  99.0            # example stop‐loss price ($1 risk)
TP    = 102.0            # example take‐profit price ($2 reward)

# ── Start fill monitor in background thread ─────────────────────────────────
def start_fill_monitor():
    """
    Launch fill_monitor.main() in a daemon thread to
    poll Alpaca for fills and update realized PnL in trade_log.csv.
    """
    thread = threading.Thread(target=fill_monitor.main, daemon=True)
    thread.start()

# ── Main trading loop ───────────────────────────────────────────────────────
def main() -> None:
    # 1) Start the fill monitor
    start_fill_monitor()

    # 2) Fetch symbols to trade
    tickers = fetch_premarket_data()   # e.g. ["AAPL", "MSFT"]
    if not tickers:
        print("No symbols to trade.")
        return

    print(f"\n===== {dt.datetime.utcnow():%Y-%m-%d %H:%M:%S} UTC =====")
    for tkr in tickers:
        # 3) Get Greeks sentiment & size multiplier
        g = greeks_trade_score(tkr)

        # 4) Compute position size with Greeks & Black‐Scholes vol‐edge
        size, risk_used, budget_left = calculate_position_size(
            NAV, ENTRY, STOP, tkr, size_mult=g["size_mult"]
        )

        # 5) Log sizing info to console
        print(
            f"{tkr} sentiment={g['sentiment']:.2f} size_mult={g['size_mult']:.1f} "
            f"=> size {size} shares | risk ${risk_used:.2f} "
            f"| budget left ${budget_left:.2f}"
        )

        # 6) Place bracket order (SIM or live)
        order_id = place_trade(tkr, size, ENTRY, STOP, TP)
        print("Order ID:", order_id)

# ── Run when executed directly ───────────────────────────────────────────────
if __name__ == "__main__":
    main()
