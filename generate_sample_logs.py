"""
generate_sample_logs.py
-----------------------
Run this script AFTER setting environment variables to place one MARKET and
one LIMIT order on the Binance Futures Testnet, generating the required log files.

Usage:
    set BINANCE_API_KEY=<your_key>
    set BINANCE_API_SECRET=<your_secret>
    .venv\Scripts\python.exe generate_sample_logs.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bot.client import BinanceAPIError, BinanceFuturesClient, NetworkError
from bot.logging_config import setup_logging
from bot.orders import place_order

setup_logging("INFO")

api_key = os.getenv("BINANCE_API_KEY", "").strip()
api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

if not api_key or not api_secret:
    print("❌  Please set BINANCE_API_KEY and BINANCE_API_SECRET first.")
    sys.exit(1)

client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)

print("\n" + "=" * 60)
print("  STEP 1: Connectivity check — server time")
print("=" * 60)
ts = client.get_server_time()
print(f"  Server time: {ts}\n")

print("=" * 60)
print("  STEP 2: Placing MARKET BUY order")
print("=" * 60)
try:
    place_order(
        client=client,
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity="0.001",
    )
except (BinanceAPIError, NetworkError, ValueError) as e:
    print(f"  ❌  Market order failed: {e}")

print("=" * 60)
print("  STEP 3: Placing LIMIT SELL order (above market to stay open)")
print("=" * 60)
try:
    place_order(
        client=client,
        symbol="BTCUSDT",
        side="SELL",
        order_type="LIMIT",
        quantity="0.001",
        price="999999",   # Far above market — will stay as OPEN/NEW on testnet
    )
except (BinanceAPIError, NetworkError, ValueError) as e:
    print(f"  ❌  Limit order failed: {e}")

print("\n✅  Done! Check logs/trading_bot.log for full request/response details.\n")
