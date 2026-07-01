"""
This is where the actual order gets put together and sent off.
Takes whatever the user typed in, validates it, figures out what extra
params each order type needs (like timeInForce for LIMIT), and sends it
through the client.
"""

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from .client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderRequest:
    """Basically just holds everything needed to place one order."""

    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None

    def summary(self) -> str:
        parts = [
            f"symbol={self.symbol}",
            f"side={self.side}",
            f"type={self.order_type}",
            f"quantity={self.quantity}",
        ]
        if self.price is not None:
            parts.append(f"price={self.price}")
        if self.stop_price is not None:
            parts.append(f"stop_price={self.stop_price}")
        return ", ".join(parts)


class OrderManager:
    """Validates input and actually sends the order to Binance."""

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def build_order_request(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
    ) -> OrderRequest:
        """Runs everything through the validators first, raises ValidationError if something's off."""
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        quantity = validate_quantity(quantity)
        price = validate_price(price, order_type)
        if order_type == "STOP":
            stop_price = validate_stop_price(stop_price, order_type)

        return OrderRequest(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

    def place_order(self, order: OrderRequest) -> Dict[str, Any]:
        """Sends the order to Binance and gives back whatever it responds with."""
        logger.info("Placing order: %s", order.summary())

        params: Dict[str, Any] = {
            "symbol": order.symbol,
            "side": order.side,
            "type": order.order_type,
            "quantity": order.quantity,
        }

        if order.order_type == "LIMIT":
            params["price"] = order.price
            params["timeInForce"] = "GTC"
        elif order.order_type == "STOP":
            # bonus order type - stop-limit. becomes a limit order once
            # price hits stop_price
            params["price"] = order.price
            params["stopPrice"] = order.stop_price
            params["timeInForce"] = "GTC"

        try:
            response = self.client.place_order(**params)
            logger.info(
                "Order placed successfully: orderId=%s status=%s",
                response.get("orderId"), response.get("status"),
            )
            return response
        except BinanceAPIError as exc:
            logger.error("Order rejected by API: %s", exc)
            raise
        except BinanceNetworkError as exc:
            logger.error("Order failed due to network error: %s", exc)
            raise
