# src/trade_logger.py
import csv, pathlib, datetime as dt

LOG_PATH = pathlib.Path("trade_log.csv")
HEADER = ["ts", "ticker", "qty", "side", "entry", "stop", "tp",
          "order_id", "realized_pnl"]

def _ensure_header():
    if not LOG_PATH.exists():
        with LOG_PATH.open("w", newline="") as f:
            csv.writer(f).writerow(HEADER)

def log_order(ticker, qty, entry, stop, tp, order_id, side="buy"):
    _ensure_header()
    with LOG_PATH.open("a", newline="") as f:
        csv.writer(f).writerow([
            dt.datetime.utcnow().isoformat(timespec="seconds"),
            ticker, qty, side, entry, stop, tp, order_id, ""
        ])

def update_pnl(order_id, pnl):
    if not LOG_PATH.exists():
        return
    with LOG_PATH.open("r", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r["order_id"] == order_id:
            r["realized_pnl"] = f"{pnl:.2f}"
            break
    with LOG_PATH.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader(); w.writerows(rows)
