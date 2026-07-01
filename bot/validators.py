"""
All the input validation lives here so I'm not checking things in
random places across the CLI and API code. Also makes it easy to test
this part on its own.
"""

import re

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}
# binance futures symbols are just uppercase letters/numbers, e.g. BTCUSDT
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


class ValidationError(ValueError):
    """Raised when something the user typed in doesn't check out."""


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValidationError("Symbol is required, e.g. BTCUSDT.")
    symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected an uppercase alphanumeric "
            f"trading pair, e.g. BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    if not side:
        raise ValidationError("Side is required (BUY or SELL).")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of {sorted(VALID_SIDES)}.")
    return side


def validate_order_type(order_type: str) -> str:
    if not order_type:
        raise ValidationError("Order type is required (MARKET, LIMIT, or STOP).")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of {sorted(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity) -> float:
    if quantity is None:
        raise ValidationError("Quantity is required.")
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be numeric, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError("Quantity must be a positive number.")
    return quantity


def validate_price(price, order_type: str, field_name: str = "price"):
    # price is only actually required for LIMIT and STOP orders
    if order_type in {"LIMIT", "STOP"}:
        if price is None:
            raise ValidationError(f"--{field_name} is required for {order_type} orders.")
        try:
            price = float(price)
        except (TypeError, ValueError):
            raise ValidationError(f"{field_name} must be numeric, got '{price}'.")
        if price <= 0:
            raise ValidationError(f"{field_name} must be a positive number.")
    return price


def validate_stop_price(stop_price, order_type: str):
    return validate_price(stop_price, order_type, field_name="stop-price")
