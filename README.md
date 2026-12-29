# QuantBot

This is an early prototype I started in May 2025. It is the skeleton of an
equity trading bot that sizes positions from a daily risk budget and sends
bracket orders to a paper account. I keep it public as a record of where I
started, but it is not a working strategy and I never tested it for an edge.

My current research and software are at
[samuelpasquale.github.io](https://samuelpasquale.github.io/).

## What is here

| File | What it does |
|---|---|
| `src/main.py` | Runs one pass through the list of symbols: score, size, order. |
| `src/position_sizer.py` | Calculates position size from a daily risk budget and a per-trade risk cap. |
| `src/bs_metrics.py` | Calculates the Black-Scholes price and implied volatility (through `py_vollib`), delta, gamma and vega from the closed forms, and the one-day expected move. |
| `src/vol_edge.py` | Calculates a size multiplier by comparing realized volatility to the implied volatility of the at-the-money call. |
| `src/greeks_analysis.py` | Calculates a score from the nearest-expiry option chain (Tradier API). |
| `src/trade_executor.py` | Sends bracket orders through the Alpaca paper API, or simulates them when no keys are set. |
| `src/fill_monitor.py`, `src/trade_logger.py` | Check for fills and keep a CSV log of orders. |
| `src/dashboard.py` | Shows the order log on a Streamlit page. |

## What is missing

- There is no entry signal. The list of symbols is fixed, and the entry, stop
  and target prices in `src/main.py` are placeholders.
- I never backtested any of it, so the size multipliers are just ideas that
  still need to be tested.
- It was only ever connected to paper and sandbox endpoints.

## Running it

```
python -m venv .venv
pip install -r requirements.txt
python src/main.py
```

If you don't set any API keys, it runs in simulation and prints the orders it
would have sent. The keys are read from the environment (`ALPACA_KEY`,
`ALPACA_SECRET`, `TRADIER_KEY`) and none are stored in the repository.
