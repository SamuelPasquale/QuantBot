#!/usr/bin/env python3
"""
test_tradier.py

Quick script to verify your **sandbox** Tradier API key for option expirations.
Run this after activating your virtual environment:

    python test_tradier.py

Expected output:
  • 200 { ... }    → sandbox endpoint works
  • 401 / 403 JSON → key not entitled (unlikely in sandbox)
  • ConnectionError → something else is wrong
"""

import os
import requests

def main():
    KEY = os.getenv("TRADIER_KEY", "")
    if not KEY:
        print("Error: TRADIER_KEY environment variable not set.")
        return

    # Use the sandbox domain for sandbox-issued tokens
    url = "https://sandbox.tradier.com/v1/markets/options/expirations"
    headers = {
        "Authorization": f"Bearer {KEY}",
        "Accept": "application/json"
    }
    params = {"symbol": "AAPL"}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=6)
        print(response.status_code)
        print(response.text)
    except requests.exceptions.RequestException as e:
        print("Request failed:", e)

if __name__ == "__main__":
    main()
