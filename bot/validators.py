"""
Input validation for order parameters.
All validators raise ValueError with human-readable messages on failure.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}


def validate_symbol(symbol: str) -> str:
    """
    Ensure the symbol is a non-empty uppercase alphanumeric string.

    Args:
        symbol: Trading pair, e.g. 'BTCUSDT'.

    Returns:
        Normalised (uppercase) symbol.

    Raises:
        ValueError: If the symbol is empty or contains invalid characters.
    """
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol must not be empty.")
    if not symbol.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' contains invalid characters. "
            "Only alphanumeric characters are allowed (e.g. BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    """
    Ensure the order side is BUY or SELL.

    Args:
        side: Order direction string.

    Returns:
        Normalised side string.

    Raises:
        ValueError: If the side is not in VALID_SIDES.
    """
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """
    Ensure the order type is supported.

    Args:
        order_type: Order type string.

    Returns:
        Normalised order type string.

    Raises:
        ValueError: If the order type is not in VALID_ORDER_TYPES.
    """
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> Decimal:
    """
    Parse and validate the order quantity.

    Args:
        quantity: Quantity as a string or float.

    Returns:
        Quantity as a Decimal.

    Raises:
        ValueError: If quantity cannot be parsed or is not positive.
    """
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    return qty


def validate_price(price: str | float | None, order_type: str) -> Optional[Decimal]:
    """
    Parse and validate the order price.

    Price is required for LIMIT and STOP orders; ignored for MARKET/STOP_MARKET.

    Args:
        price: Price as a string, float, or None.
        order_type: The order type (determines whether price is required).

    Returns:
        Price as a Decimal, or None for market-style orders.

    Raises:
        ValueError: If price is required but missing/invalid, or if negative.
    """
    needs_price = order_type in {"LIMIT", "STOP"}

    if price is None or str(price).strip() == "":
        if needs_price:
            raise ValueError(
                f"Price is required for {order_type} orders."
            )
        return None

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be positive, got {p}.")
    return p


def validate_stop_price(stop_price: str | float | None, order_type: str) -> Optional[Decimal]:
    """
    Parse and validate the stop price for stop orders.

    Stop price is required when order_type is STOP or STOP_MARKET.

    Args:
        stop_price: Stop price as a string, float, or None.
        order_type: The order type.

    Returns:
        Stop price as a Decimal, or None.

    Raises:
        ValueError: If stop price is required but missing/invalid.
    """
    needs_stop = order_type in {"STOP", "STOP_MARKET"}

    if stop_price is None or str(stop_price).strip() == "":
        if needs_stop:
            raise ValueError(
                f"Stop price (--stop-price) is required for {order_type} orders."
            )
        return None

    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be positive, got {sp}.")
    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> dict:
    """
    Run all validations and return a clean parameter dictionary.

    Args:
        symbol: Trading pair symbol.
        side: BUY or SELL.
        order_type: MARKET, LIMIT, STOP, or STOP_MARKET.
        quantity: Order quantity.
        price: Limit/stop-limit price (optional for market orders).
        stop_price: Trigger price for stop orders.

    Returns:
        Dictionary of validated and normalised parameters with Decimal values.
    """
    validated_symbol = validate_symbol(symbol)
    validated_side = validate_side(side)
    validated_type = validate_order_type(order_type)
    validated_qty = validate_quantity(quantity)
    validated_price = validate_price(price, validated_type)
    validated_stop = validate_stop_price(stop_price, validated_type)

    return {
        "symbol": validated_symbol,
        "side": validated_side,
        "order_type": validated_type,
        "quantity": validated_qty,
        "price": validated_price,
        "stop_price": validated_stop,
    }
