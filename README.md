# Binance Futures Testnet Trading Bot

An async CLI trading bot for the **Binance Futures Testnet (USDT-M)**: 
Built with `httpx`, `pydantic`, `typer`, and `rich`.

## Architecture

```
trading_bot/
├── config.py           # Pydantic Settings — env validation at startup
├── client.py           # Async httpx client, HMAC-SHA256 signing, retry, rate-limit tracking
├── models.py           # Strict Pydantic schemas for requests & responses
├── logging_config.py   # Logging - Rich terminal + timestamped file handler
├── orders.py           # Async order execution — bridges models to client
cli.py                  # Typer + Rich CLI with color-coded tables & spinners
```

### Key Engineering Decisions

| Concern | Implementation |
|---|---|
| **Async I/O** | `httpx.AsyncClient` — non-blocking HTTP, connection pooling |
| **Config validation** | `pydantic-settings` — fails fast on missing/invalid env vars |
| **Data integrity** | Pydantic models with enums, conditional validators, typed API responses |
| **Resilience** | Exponential backoff retry (3 attempts) on `TransportError` |
| **Rate limits** | `X-MBX-USED-WEIGHT-1M` header extracted and logged every request |
| **CLI UX** | `typer` + `rich` — styled tables, spinners, error panels |
| **Bonus order** | `STOP_MARKET` fully supported as third order type |

---

## Quick Start

### 1. Prerequisites

- Python 3.10+
- Binance Futures Testnet account: [testnet.binancefuture.com](https://testnet.binancefuture.com)

### 2. Clone and install

```bash
git clone https://github.com/Sia-asrani/Binance-bot.git
cd Binance-bot

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure

```bash
cp .env.example .env
# Edit .env with your "testnet" API key and secret
```

### 4. Run

The commands below assume `cli.py` is run from the repo root, after the venv is activated.

**Market Order** — buy 0.002 BTC at market price:
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --qty 0.002
```

**Limit Order** — sell 0.001 BTC at 105,000 USDT:
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 105000
```

**Stop-Market Order** *(bonus)* — trigger buy when price hits 110,000:
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --qty 0.001 --stop-price 110000
```

**Short flags:**
```bash
python cli.py -s ETHUSDT -d SELL -t MARKET -q 0.05
```

### 5. Help

```bash
python cli.py --help
```

---

## Output Preview

The bot renders **Rich-formatted tables** for both request summaries and API responses:

```
┌──────────────────────┐
│  Order Request       │
├──────────┬───────────┤
│ Symbol   │ BTCUSDT   │
│ Side     │ BUY       │
│ Type     │ MARKET    │
│ Quantity │ 0.002     │
└──────────┴───────────┘
Placing order...
┌──────────────────────────┐
│  Order Response          │
├──────────────┬───────────┤
│ Order ID     │ 123456789 │
│ Status       │ FILLED    │
│ Executed Qty │ 0.002     │
│ Avg Price    │ 97421.30  │
└──────────────┴───────────┘
Rate limit weight: 5/1200
+-------------------------------+
| Order placed successfully!    |
+-------------------------------+
```

---

## Logging

All requests, responses, retries, and errors are logged to both the terminal (via `RichHandler`) and `trading_bot.log` file.

---

## Assumptions

- Only USDT-M futures pairs are supported (no COIN-M).
- `--price` is required for LIMIT orders and `--stop-price` is required for STOP_MARKET; both are rejected/ignored for MARKET orders.
- Quantity and price precision follow whatever the symbol allows on testnet — no local rounding/step-size logic is applied beyond what the API itself enforces.
- This is a submission-order tool, not a strategy engine — no position sizing, PnL tracking, or risk checks beyond what Binance itself enforces.


---

## Notes on using AI in this project

I used Claude (Opus, with the codebase as context) while building this — mostly for scaffolding the Pydantic models once I'd already decided the schema, and for writing the retry/backoff logic in the httpx client, which I then tested against manufactured timeout and 5xx scenarios.

The design decisions were mine: the async client boundary (one `AsyncClient` per session, not constructed per-request), the split between `client.py` (transport + HMAC signing) and `orders.py` (order logic), and putting validation in the Pydantic models rather than scattered checks in the CLI layer. I went back over the AI-generated pieces and rewrote anything that didn't fit that structure.

Rate-limit tracking (`X-MBX-USED-WEIGHT-1M`) and the STOP_MARKET bonus order were added after I had market and limit orders working end-to-end on testnet.


