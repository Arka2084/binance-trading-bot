"""
Binance Futures Testnet REST API client.

Handles request signing, session management, and raw HTTP calls.
All public methods return the parsed JSON response from Binance.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from decimal import Decimal
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .logging_config import setup_logging

logger = logging.getLogger("trading_bot.client")

# Ensure the logger is configured even when this module is imported standalone
setup_logging()


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-OK HTTP status or an error payload."""

    def __init__(self, code: int, message: str, http_status: int = 200):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(f"Binance API error {code}: {message} (HTTP {http_status})")


class NetworkError(Exception):
    """Raised for connection timeouts and other network-level failures."""


class BinanceFuturesClient:
    """
    Lightweight wrapper around the Binance Futures REST API (USDT-M).

    Attributes:
        base_url: Testnet base URL (default: https://testnet.binancefuture.com).
        api_key: Binance Futures Testnet API key.
        api_secret: Corresponding secret key used for request signing.
        timeout: HTTP request timeout in seconds.
    """

    DEFAULT_BASE_URL = "https://demo-fapi.binance.com"
    _RECV_WINDOW = 5000  # milliseconds

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: int = 10,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("Both api_key and api_secret must be provided.")

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = timeout

        self._session = self._build_session()
        logger.info("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Session setup
    # ------------------------------------------------------------------

    def _build_session(self) -> requests.Session:
        """Create a requests.Session with retry logic and default headers."""
        session = requests.Session()
        session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "DELETE"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    # ------------------------------------------------------------------
    # Signing helpers
    # ------------------------------------------------------------------

    def _timestamp(self) -> int:
        """Current UTC timestamp in milliseconds."""
        return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        """
        Generate an HMAC-SHA256 signature for the given parameter dictionary.

        Args:
            params: Query/body parameters (without signature).

        Returns:
            Hex-encoded HMAC-SHA256 signature string.
        """
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    # ------------------------------------------------------------------
    # Core HTTP methods
    # ------------------------------------------------------------------

    def _get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, signed: bool = False) -> Any:
        """
        Send a signed or unsigned GET request.

        Args:
            endpoint: API path, e.g. '/fapi/v1/order'.
            params: URL query parameters.
            signed: Whether to add timestamp + signature.

        Returns:
            Parsed JSON response.
        """
        params = params or {}
        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = self._RECV_WINDOW
            params["signature"] = self._sign(params)

        url = f"{self.base_url}{endpoint}"
        logger.info("GET %s | params=%s", url, self._redact(params))

        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.Timeout:
            logger.error("GET %s timed out after %ds", url, self.timeout)
            raise NetworkError(f"Request to {url} timed out.")
        except requests.exceptions.RequestException as exc:
            logger.error("GET %s network error: %s", url, exc)
            raise NetworkError(f"Network error: {exc}") from exc

        return self._handle_response(response)

    def _post(self, endpoint: str, params: Dict[str, Any]) -> Any:
        """
        Send a signed POST request.

        Args:
            endpoint: API path, e.g. '/fapi/v1/order'.
            params: Form-encoded body parameters.

        Returns:
            Parsed JSON response.
        """
        params["timestamp"] = self._timestamp()
        params["recvWindow"] = self._RECV_WINDOW
        params["signature"] = self._sign(params)

        url = f"{self.base_url}{endpoint}"
        logger.info("POST %s | body=%s", url, self._redact(params))

        try:
            response = self._session.post(url, data=params, timeout=self.timeout)
        except requests.exceptions.Timeout:
            logger.error("POST %s timed out after %ds", url, self.timeout)
            raise NetworkError(f"Request to {url} timed out.")
        except requests.exceptions.RequestException as exc:
            logger.error("POST %s network error: %s", url, exc)
            raise NetworkError(f"Network error: {exc}") from exc

        return self._handle_response(response)

    def _handle_response(self, response: requests.Response) -> Any:
        """
        Parse and validate an HTTP response.

        Raises:
            BinanceAPIError: For non-2xx responses or Binance error payloads.

        Returns:
            Parsed JSON body.
        """
        logger.info(
            "Response HTTP %d | body=%s",
            response.status_code,
            response.text[:500],  # Truncate very long responses in logs
        )
        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response: %s", response.text[:200])
            raise BinanceAPIError(
                code=-1,
                message=f"Non-JSON response: {response.text[:200]}",
                http_status=response.status_code,
            )

        if not response.ok or (isinstance(data, dict) and "code" in data and data["code"] != 200):
            if isinstance(data, dict):
                code = data.get("code", response.status_code)
                msg = data.get("msg", response.reason)
            else:
                code = response.status_code
                msg = str(data)
            logger.error("Binance API error %s: %s", code, msg)
            raise BinanceAPIError(code=code, message=msg, http_status=response.status_code)

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        data = self._get("/fapi/v1/time")
        return data["serverTime"]

    def get_account_info(self) -> Dict[str, Any]:
        """Fetch authenticated account information."""
        return self._get("/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """
        Place a new order on Binance Futures.

        Args:
            symbol: Trading pair (e.g. 'BTCUSDT').
            side: 'BUY' or 'SELL'.
            order_type: 'MARKET', 'LIMIT', 'STOP', or 'STOP_MARKET'.
            quantity: Order quantity.
            price: Limit price (required for LIMIT / STOP).
            stop_price: Trigger price (required for STOP / STOP_MARKET).
            time_in_force: Time-in-force policy for limit orders (default 'GTC').

        Returns:
            Binance order response dictionary.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type in {"LIMIT", "STOP"}:
            params["timeInForce"] = time_in_force

        if price is not None:
            params["price"] = str(price)

        if stop_price is not None:
            params["stopPrice"] = str(stop_price)

        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol, side, order_type, quantity, price, stop_price,
        )
        response = self._post("/fapi/v1/order", params)
        logger.info("Order placed successfully | orderId=%s", response.get("orderId"))
        return response

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """
        Retrieve status of an existing order.

        Args:
            symbol: Trading pair.
            order_id: Numeric order ID returned by place_order.

        Returns:
            Order details dictionary.
        """
        return self._get(
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """
        Cancel an open order.

        Args:
            symbol: Trading pair.
            order_id: Numeric order ID.

        Returns:
            Cancellation response dictionary.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "orderId": order_id,
            "timestamp": self._timestamp(),
            "recvWindow": self._RECV_WINDOW,
        }
        params["signature"] = self._sign(params)

        url = f"{self.base_url}/fapi/v1/order"
        logger.info("DELETE %s | params=%s", url, params)

        try:
            response = self._session.delete(url, params=params, timeout=self.timeout)
        except requests.exceptions.Timeout:
            raise NetworkError(f"Cancel request to {url} timed out.")
        except requests.exceptions.RequestException as exc:
            raise NetworkError(f"Network error: {exc}") from exc

        return self._handle_response(response)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _redact(params: Dict[str, Any]) -> Dict[str, Any]:
        """Return a copy of params with the signature value redacted for logging."""
        redacted = dict(params)
        if "signature" in redacted:
            redacted["signature"] = "***"
        return redacted
