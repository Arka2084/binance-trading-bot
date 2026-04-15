"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage:
    python cli.py place-order --help
    python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
    python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 80000
    python cli.py account-info
"""

from __future__ import annotations

import io

import argparse
import json
import logging
import os
import sys
from pathlib import Path

# Ensure the project root is on sys.path when running as a script
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bot.client import BinanceAPIError, BinanceFuturesClient, NetworkError
from bot.logging_config import setup_logging
from bot.orders import place_order

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logger = logging.getLogger("trading_bot.cli")


def _get_client() -> BinanceFuturesClient:
    """
    Construct a BinanceFuturesClient from environment variables.

    Required environment variables:
        BINANCE_API_KEY    – Testnet API key
        BINANCE_API_SECRET – Testnet secret key

    Optional:
        BINANCE_BASE_URL   – Override base URL (default: https://testnet.binancefuture.com)

    Raises:
        SystemExit: If required credentials are missing.
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n[ERROR] Missing API credentials.\n"
            "   Set the following environment variables before running:\n"
            "     BINANCE_API_KEY=<your-testnet-api-key>\n"
            "     BINANCE_API_SECRET=<your-testnet-secret>\n",
            file=sys.stderr,
        )
        sys.exit(1)

    base_url = os.getenv("BINANCE_BASE_URL", BinanceFuturesClient.DEFAULT_BASE_URL)
    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------


def cmd_place_order(args: argparse.Namespace) -> None:
    """Handler for the 'place-order' sub-command."""
    client = _get_client()

    try:
        place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(f"\n[ERROR] Validation error: {exc}\n", file=sys.stderr)
        logger.error("Validation error: %s", exc)
        sys.exit(2)
    except BinanceAPIError as exc:
        print(f"\n[ERROR] Binance API error [{exc.code}]: {exc.message}\n", file=sys.stderr)
        logger.error("Binance API error: %s", exc)
        sys.exit(3)
    except NetworkError as exc:
        print(f"\n[ERROR] Network error: {exc}\n", file=sys.stderr)
        logger.error("Network error: %s", exc)
        sys.exit(4)


def cmd_account_info(args: argparse.Namespace) -> None:  # noqa: ARG001
    """Handler for the 'account-info' sub-command."""
    client = _get_client()

    try:
        info = client.get_account_info()
    except (BinanceAPIError, NetworkError) as exc:
        print(f"\n[ERROR] Failed to retrieve account info: {exc}\n", file=sys.stderr)
        logger.error("Account info error: %s", exc)
        sys.exit(3)

    print("\n=== ACCOUNT INFORMATION ===")
    print("─" * 60)
    key_fields = ["totalWalletBalance", "totalUnrealizedProfit", "totalMarginBalance",
                  "availableBalance", "maxWithdrawAmount"]
    for field in key_fields:
        val = info.get(field)
        if val is not None:
            print(f"  {field:<26}: {val}")
    print("─" * 60)
    print(f"\n  Assets ({len(info.get('assets', []))} entries) — full JSON below:")
    print(json.dumps(info, indent=2, default=str))


def cmd_server_time(args: argparse.Namespace) -> None:  # noqa: ARG001
    """Handler for the 'server-time' sub-command."""
    client = _get_client()
    try:
        ts = client.get_server_time()
        print(f"\n[OK] Binance server time (ms): {ts}\n")
    except (BinanceAPIError, NetworkError) as exc:
        print(f"\n[ERROR] {exc}\n", file=sys.stderr)
        sys.exit(3)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level argument parser with all sub-commands."""
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet (USDT-M) trading bot CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Environment variables:
  BINANCE_API_KEY      Your Binance Futures Testnet API key (required)
  BINANCE_API_SECRET   Your Binance Futures Testnet secret key (required)
  BINANCE_BASE_URL     Override the API base URL (optional)

Examples:
  # Market buy 0.001 BTC
  python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit sell 0.001 BTC at $95,000
  python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000

  # Stop Market (trigger sell if price drops to $80,000)
  python cli.py place-order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 80000

  # Stop Limit (trigger limit sell at $79,500 if price drops to $80,000)
  python cli.py place-order --symbol BTCUSDT --side SELL --type STOP --quantity 0.001 --price 79500 --stop-price 80000

  # Check account balance
  python cli.py account-info

  # Check Binance server connectivity
  python cli.py server-time
        """,
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity for the log file (default: INFO)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- place-order ---
    po = subparsers.add_parser(
        "place-order",
        help="Place a new futures order",
        description="Submit a MARKET, LIMIT, STOP, or STOP_MARKET order.",
    )
    po.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    po.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order direction",
    )
    po.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP", "STOP_MARKET"],
        type=str.upper,
        dest="type",
        help="Order type",
    )
    po.add_argument("--quantity", required=True, type=str, help="Order quantity")
    po.add_argument(
        "--price",
        default=None,
        type=str,
        help="Limit price (required for LIMIT and STOP order types)",
    )
    po.add_argument(
        "--stop-price",
        default=None,
        type=str,
        dest="stop_price",
        help="Stop/trigger price (required for STOP and STOP_MARKET order types)",
    )
    po.set_defaults(func=cmd_place_order)

    # --- account-info ---
    ai = subparsers.add_parser("account-info", help="Display account balance and info")
    ai.set_defaults(func=cmd_account_info)

    # --- server-time ---
    st = subparsers.add_parser("server-time", help="Fetch Binance server time (connectivity check)")
    st.set_defaults(func=cmd_server_time)

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    # Force UTF-8 output on Windows to handle special characters in API responses
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = build_parser()
    args = parser.parse_args()

    # Initialise logging before anything else
    setup_logging(log_level=args.log_level)
    logger.info("CLI invoked with args: %s", vars(args))

    args.func(args)


if __name__ == "__main__":
    main()
