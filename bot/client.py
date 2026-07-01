"""
This handles talking to the Binance Futures Testnet API directly.
Signing requests, sending them, and logging what comes back (or what
goes wrong). Kept it separate from the CLI/order logic so this file
only cares about the actual HTTP/API side of things.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when Binance sends back an error response."""

    def __init__(self, status_code: int, code: Optional[int], message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code} (HTTP {status_code}): {message}")


class BinanceNetworkError(Exception):
    """Raised when the request itself fails - timeout, no internet, etc."""


class BinanceFuturesClient:
    """
    Small wrapper around Binance's USDT-M Futures Testnet REST API.
    Only has what this project needs - placing orders, and a way to
    check the account/credentials are working.

    Every request and response gets logged (success or failure), which
    was one of the requirements and also just makes debugging way easier
    when an order gets rejected.
    """

    BASE_URL = "https://demo-fapi.binance.com"
    RECV_WINDOW = 5000  # how long (ms) a signed request is valid for

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must both be provided.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign(self, params: Dict[str, Any]) -> str:
        """Builds the HMAC-SHA256 signature Binance needs on every signed call."""
        query_string = urlencode(params, doseq=True)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _redact(params: Dict[str, Any]) -> Dict[str, Any]:
        """Don't want the actual signature showing up in the log file."""
        redacted = dict(params)
        if "signature" in redacted:
            redacted["signature"] = "***REDACTED***"
        return redacted

    def _signed_request(self, method: str, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        params = {k: v for k, v in params.items() if v is not None}
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = self.RECV_WINDOW
        params["signature"] = self._sign(params)

        url = f"{self.BASE_URL}{path}"
        logger.info("REQUEST %s %s | params=%s", method, url, self._redact(params))

        try:
            response = self.session.request(method, url, params=params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR on %s %s: %s", method, url, exc)
            raise BinanceNetworkError(str(exc)) from exc

        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}

        if response.ok:
            logger.info("RESPONSE %s %s | http_status=%s body=%s", method, url, response.status_code, data)
            return data

        error_code = data.get("code") if isinstance(data, dict) else None
        error_msg = data.get("msg") if isinstance(data, dict) else str(data)
        logger.error(
            "API ERROR %s %s | http_status=%s code=%s msg=%s",
            method, url, response.status_code, error_code, error_msg,
        )
        raise BinanceAPIError(response.status_code, error_code, error_msg)

    def place_order(self, **params: Any) -> Dict[str, Any]:
        """Hits POST /fapi/v1/order to create a new order."""
        return self._signed_request("POST", "/fapi/v1/order", params)

    def get_account_info(self) -> Dict[str, Any]:
        """Hits GET /fapi/v2/account - just used to check the keys actually work."""
        return self._signed_request("GET", "/fapi/v2/account", {})
