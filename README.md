# Binance Futures Testnet Trading Bot

A clean, production-ready Python CLI trading bot targeting the **Binance Futures Testnet (USDT-M)**. Supports MARKET, LIMIT, and STOP / STOP\_MARKET orders with structured logging, robust error handling, and a modular architecture.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Setup](#setup)
3. [Configuration](#configuration)
4. [Project Structure](#project-structure)
5. [How to Run](#how-to-run)
6. [Run Examples](#run-examples)
7. [Log Files](#log-files)
8. [Assumptions & Design Decisions](#assumptions--design-decisions)

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | ≥ 3.9 |
| pip | any recent version |

---

## Setup

### 1. Get Testnet Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com) and log in with your GitHub account.
2. Navigate to **API Management** and generate a new key pair.
3. Copy the **API Key** and **Secret Key** – you will need them in the next step.

### 2. Clone / Download the Project

```bash
git clone https://github.com/<your-username>/binance-trading-bot.git
cd binance-trading-bot/trading_bot
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Configuration

The bot reads credentials from **environment variables** (never hard-coded).

| Variable | Required | Description |
|---|---|---|
| `BINANCE_API_KEY` | ✅ | Your Testnet API key |
| `BINANCE_API_SECRET` | ✅ | Your Testnet secret key |
| `BINANCE_BASE_URL` | optional | Override API base URL (default: `https://demo-fapi.binance.com`) |

### Set Environment Variables

**Windows (PowerShell)**
```powershell
$env:BINANCE_API_KEY    = "your_api_key_here"
$env:BINANCE_API_SECRET = "your_secret_here"
```

**Windows (Command Prompt)**
```cmd
set BINANCE_API_KEY=your_api_key_here
set BINANCE_API_SECRET=your_secret_here
```

**macOS / Linux (bash/zsh)**
```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_secret_here"
```

> **Tip:** Put the `export` lines in a `.env` file and source it: `source .env`

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # Binance REST API client (signing, HTTP, retries)
│   ├── orders.py            # Order placement logic + formatted output
│   ├── validators.py        # Input validation (raises ValueError on bad input)
│   └── logging_config.py   # Rotating file + console logging setup
├── logs/                    # Created automatically; contains trading_bot.log
├── cli.py                   # CLI entry point (argparse)
├── requirements.txt
└── README.md
```

---

## How to Run

```
python cli.py <command> [options]
```

### Available Commands

| Command | Description |
|---|---|
| `place-order` | Submit a futures order |
| `account-info` | Display account balance |
| `server-time` | Connectivity check – fetch server time |

### `place-order` Options

| Flag | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, `STOP`, or `STOP_MARKET` |
| `--quantity` | ✅ | Order quantity |
| `--price` | LIMIT / STOP | Limit price |
| `--stop-price` | STOP / STOP_MARKET | Trigger price |
| `--log-level` | optional | `DEBUG`, `INFO`, `WARNING`, `ERROR` (default: `INFO`) |

---

## Run Examples

### Market BUY

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

**Expected output:**
```
────────────────────────────────────────────────────────────
  📋  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Order Type : MARKET
  Quantity   : 0.001
────────────────────────────────────────────────────────────

────────────────────────────────────────────────────────────
  ✅  ORDER RESPONSE
────────────────────────────────────────────────────────────
  Order ID          : 3941234567
  Symbol            : BTCUSDT
  Side              : BUY
  Type              : MARKET
  Status            : FILLED
  Quantity          : 0.001
  Executed Qty      : 0.001
  Avg Price         : 84250.50
────────────────────────────────────────────────────────────

  🎉  Order placed successfully!
```

---

### Limit SELL

```bash
python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
```

---

### Stop Market SELL (Bonus – Stop-Limit variant)

```bash
python cli.py place-order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 80000
```

---

### Stop-Limit SELL

```bash
python cli.py place-order --symbol BTCUSDT --side SELL --type STOP --quantity 0.001 --price 79500 --stop-price 80000
```

---

### Account Info

```bash
python cli.py account-info
```

---

### Connectivity / Server Time

```bash
python cli.py server-time
```

---

### Debug Logging

```bash
python cli.py --log-level DEBUG place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

## Log Files

All activity is logged to `logs/trading_bot.log` (rotating, max 5 MB, 3 backups).

Sample log entries:

```
2025-01-15T09:42:11 | INFO     | trading_bot.cli    | CLI invoked with args: {'command': 'place-order', ...}
2025-01-15T09:42:11 | INFO     | trading_bot.client | BinanceFuturesClient initialised (base_url=https://testnet.binancefuture.com)
2025-01-15T09:42:11 | INFO     | trading_bot.orders | Submitting BUY MARKET order | symbol=BTCUSDT qty=0.001 ...
2025-01-15T09:42:11 | INFO     | trading_bot.client | POST https://testnet.binancefuture.com/fapi/v1/order | body={...}
2025-01-15T09:42:12 | INFO     | trading_bot.client | Response HTTP 200 | body={"orderId":3941234567,...}
2025-01-15T09:42:12 | INFO     | trading_bot.client | Order placed successfully | orderId=3941234567
2025-01-15T09:42:12 | INFO     | trading_bot.orders | Order response: {"orderId": 3941234567, "status": "FILLED", ...}
```

The `logs/` directory also contains the **live log files** submitted with this project demonstrating:
- One successful **MARKET** order
- One successful **LIMIT** order

---

## Assumptions & Design Decisions

| Topic | Decision |
|---|---|
| **Credentials** | Read from environment variables only – never hard-coded or in config files |
| **Decimal arithmetic** | All prices and quantities use Python's `Decimal` to avoid floating-point precision issues |
| **Retry logic** | `urllib3.Retry` with exponential back-off for 429/5xx HTTP errors (3 attempts) |
| **Log level split** | File handler: `INFO` (configurable via `--log-level`); console handler: `WARNING` (avoids noisy terminal output during normal operation) |
| **Testnet only** | `BINANCE_BASE_URL` defaults to the testnet endpoint; override via env var for flexibility |
| **Bonus** | Implemented **Stop-Limit** (`STOP`) and **Stop-Market** (`STOP_MARKET`) as the third order type bonus |
| **No third-party SDK** | Uses `requests` directly for full transparency and minimal dependencies |
| **Time-in-force** | Defaults to `GTC` (Good Till Cancelled) for all limit orders |
| **recvWindow** | Set to 5,000 ms (Binance default is 5,000; server clock skew is typically <1 s on testnet) |
