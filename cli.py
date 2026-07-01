#!/usr/bin/env python3
"""
Command line entry point for the trading bot.

Examples:
    python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.01 --price 45000
    python cli.py --symbol BTCUSDT --side BUY  --type STOP   --quantity 0.01 --price 44000 --stop-price 44500

Needs these env vars set:
    BINANCE_TESTNET_API_KEY
    BINANCE_TESTNET_API_SECRET
"""

import argparse
import logging
import os
import sys

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import ValidationError

logger = logging.getLogger("trading_bot.cli")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair symbol, e.g. BTCUSDT")
    parser.add_argument(
        "--side", required=True, type=str.upper, choices=["BUY", "SELL"], help="Order side"
    )
    parser.add_argument(
        "--type", dest="order_type", required=True, type=str.upper,
        choices=["MARKET", "LIMIT", "STOP"], help="Order type",
    )
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument(
        "--price", type=float, default=None,
        help="Limit price (required for LIMIT and STOP orders)",
    )
    parser.add_argument(
        "--stop-price", type=float, default=None, dest="stop_price",
        help="Stop trigger price (required for STOP orders)",
    )
    return parser


def get_credentials():
    api_key = os.environ.get("BINANCE_TESTNET_API_KEY")
    api_secret = os.environ.get("BINANCE_TESTNET_API_SECRET")
    if not api_key or not api_secret:
        print(
            "ERROR: Set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET "
            "environment variables before running (check README.md).",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def main() -> None:
    setup_logging()
    parser = build_parser()
    args = parser.parse_args()

    api_key, api_secret = get_credentials()

    try:
        client = BinanceFuturesClient(api_key, api_secret)
        manager = OrderManager(client)

        order = manager.build_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print(f"Invalid input: {exc}")
        logger.error("Validation failed: %s", exc)
        sys.exit(1)

    print("\n--- Order Request ---")
    print(order.summary())

    try:
        response = manager.place_order(order)
    except BinanceAPIError as exc:
        print(f"\nOrder FAILED (API error): {exc.message} (code={exc.code})")
        sys.exit(1)
    except BinanceNetworkError as exc:
        print(f"\nOrder FAILED (network error): {exc}")
        sys.exit(1)
    except Exception as exc:  # catch-all just in case, still gets logged
        logger.exception("Unexpected error while placing order")
        print(f"\nOrder FAILED (unexpected error): {exc}")
        sys.exit(1)

    print("\n--- Order Response ---")
    print(f"orderId       : {response.get('orderId')}")
    print(f"status        : {response.get('status')}")
    print(f"executedQty   : {response.get('executedQty')}")
    print(f"avgPrice      : {response.get('avgPrice')}")
    print(f"origQty       : {response.get('origQty')}")
    print(f"side          : {response.get('side')}")
    print(f"type          : {response.get('type')}")
    print("\nOrder placed successfully.")


if __name__ == "__main__":
    main()
