"""
src/fill_monitor.py
───────────────────────────────────────────────────────────────────────────────
Polls Alpaca for FILL activities and updates realized PnL in trade_log.csv.
"""

import os
import csv
import time
from datetime import datetime, timezone, timedelta
from alpaca_trade_api import REST
from trade_logger import update_pnl

# Alpaca REST configuration
API_KEY    = os.getenv("ALPACA_KEY", "")
API_SECRET = os.getenv("ALPACA_SECRET", "")
BASE_URL   = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")

# File to persist last poll timestamp
LAST_CHECK    = "last_check.txt"
POLL_INTERVAL = 60  # seconds


def read_last_check() -> datetime:
    """
    Read the last check timestamp from file or default to 5 minutes ago.
    """
    try:
        with open(LAST_CHECK, "r") as f:
            return datetime.fromisoformat(f.read().strip())
    except Exception:
        return datetime.now(timezone.utc) - timedelta(minutes=5)


def write_last_check(ts: datetime):
    """
    Persist the current timestamp to file.
    """
    with open(LAST_CHECK, "w") as f:
        f.write(ts.isoformat())


def main():
    """
    Poll Alpaca for new fills and update realized PnL.
    Runs indefinitely in a loop every POLL_INTERVAL seconds.
    """
    api = REST(API_KEY, API_SECRET, BASE_URL, api_version='v2')
    while True:
        last_ts = read_last_check()
        try:
            activities = api.get_activities(
                activity_types=["FILL"],
                after=last_ts.isoformat()
            )
            for act in activities:
                oid        = act.order_id
                fill_price = float(act.price)
                qty        = int(act.qty)

                # Find original trade entry
                with open("trade_log.csv", newline="") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row["order_id"] == oid:
                            entry = float(row["entry"])
                            side  = row.get("side", "buy")
                            break
                    else:
                        continue  # no matching order

                # Compute PnL (positive if profitable)
                pnl = (fill_price - entry) * qty * (1 if side == "sell" else -1)

                # Update the log
                update_pnl(oid, pnl)
                print(f"Updated PnL for {oid}: {pnl:.2f}")

        except Exception as e:
            print(f"[Monitor] Poll error: {e}")

        # Save timestamp and pause
        write_last_check(datetime.now(timezone.utc))
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
