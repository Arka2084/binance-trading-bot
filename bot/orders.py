"""
Order placement logic layer.

This module sits between the CLI and the raw API client, providing
higher-level order functions and formatted result printing.
"""

from __future__ import annotations

import json
import logging
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient
from .validators import validate_all

logger = logging.getLogger("trading_bot.orders")


def _print_separator(char: str = "─", width: int = 60) -> None:
    print(char * width)


def _print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal],
    stop_price: Optional[Decimal],
) -> None:
    """Pretty-print the order request parameters before submission."""
    _print_separator()
    print("  ORDER REQUEST SUMMARY")
    _print_separator()
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Order Type : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        print(f"  Price      : {price}")
    if stop_price is not None:
        print(f"  Stop Price : {stop_price}")
    _print_separator()


def _print_order_response(response: Dict[str, Any]) -> None:
    """Pretty-print key fields from the Binance order response."""
    print()
    _print_separator()
    print("  ORDER RESPONSE")
    _print_separator()
    fields = [
        ("Order ID", "orderId"),
        ("Symbol", "symbol"),
        ("Side", "side"),
        ("Type", "type"),
        ("Status", "status"),
        ("Quantity", "origQty"),
        ("Executed Qty", "executedQty"),
        ("Avg Price", "avgPrice"),
        ("Price", "price"),
        ("Stop Price", "stopPrice"),
        ("Time In Force", "timeInForce"),
        ("Client Order ID", "clientOrderId"),
    ]
    for label, key in fields:
        value = response.get(key)
        if value not in (None, "", "0", "0.00000000", "0.000"):
            print(f"  {label:<18}: {value}")
    _print_separator()


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> Dict[str, Any]:
    """
    Validate inputs, print a summary, submit the order, and print the response.

    Args:
        client: An authenticated BinanceFuturesClient instance.
        symbol: Trading pair symbol (e.g. 'BTCUSDT').
        side: 'BUY' or 'SELL'.
        order_type: 'MARKET', 'LIMIT', 'STOP', or 'STOP_MARKET'.
        quantity: Order quantity as a string or float.
        price: Limit/stop-limit price; required for LIMIT / STOP.
        stop_price: Trigger price; required for STOP / STOP_MARKET.

    Returns:
        Raw Binance order response dict.

    Raises:
        ValueError: For invalid user inputs (propagated from validators).
        BinanceAPIError: For API-level rejections.
        NetworkError: For connection/timeout issues.
    """
    validated = validate_all(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    _print_order_summary(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated["price"],
        stop_price=validated["stop_price"],
    )

    logger.info(
        "Submitting %s %s order | symbol=%s qty=%s price=%s stop=%s",
        validated["side"],
        validated["order_type"],
        validated["symbol"],
        validated["quantity"],
        validated["price"],
        validated["stop_price"],
    )

    response = client.place_order(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated["price"],
        stop_price=validated["stop_price"],
    )

    _print_order_response(response)
    logger.info("Order response: %s", json.dumps(response, default=str))
    print("\n  [OK] Order placed successfully!\n")

    return response
