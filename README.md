# Trading Bot – Binance Futures Demo Trading (USDT-M)

This is a simple Python CLI tool that places Market and Limit orders on Binance's Futures Demo Trading (what used to be called the "Futures Testnet"). Built it for the Primetrade.ai application task. Also added a Stop-Limit order type as the bonus feature.

Note: the task mentions "testnet.binancefuture.com" — Binance has since merged that into a "Demo Trading" mode inside the regular Binance account (see setup steps below). The actual API base URL is different from what used to be the case, and this project uses the current one.

## Folder structure

```
trading_bot/
  bot/
    __init__.py
    client.py         -> talks to Binance API (signing requests, sending them, logging responses)
    orders.py          -> takes user input and builds the actual order before sending it
    validators.py       -> checks if symbol/side/quantity/price etc. are valid
    logging_config.py   -> sets up logging to console + file
  cli.py                -> the command line interface, this is what you run
  requirements.txt
  .env.example
  README.md
  logs/
```

I split things this way so the part that actually calls Binance (client.py) doesn't know or care about CLI stuff, and the CLI doesn't know how the API works internally. Made debugging easier while testing too.

## How to set it up

1. **Get Demo Trading API credentials:**
   - Log into (or create) a regular Binance.com account — email verification is enough, full KYC isn't required for demo trading.
   - Go to https://demo.binance.com/futures, or from binance.com click **More → Demo Trading** (or **Trade → Demo Trading**).
   - Click **Start Demo Trading** to activate the virtual futures account.
   - While in Demo Trading, click the account icon (top right) → **API Management** (or go directly to https://www.binance.com/en/my/settings/api-management).
   - Click **Create API**, give it a name, and copy the **API Key** and **Secret Key**.
   - No real money is involved anywhere in this process.

2. **Install requirements**

```bash
python -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Used Python 3.10 while building this, should work fine on 3.8+.

3. **Add your API keys as environment variables** (don't put them directly in the code):

```bash
export BINANCE_TESTNET_API_KEY="your_key_here"
export BINANCE_TESTNET_API_SECRET="your_secret_here"
```

(there's a `.env.example` file for reference, just copy it to `.env` and fill in your own keys)

## Running it

Market order:
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

Limit order:
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 45000
```

Stop-Limit order (the bonus one):
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.01 --price 44000 --stop-price 44500
```

After running, it prints the order you're about to send, then Binance's response (orderId, status, executedQty, avgPrice), and finally whether it succeeded or failed. Everything also gets logged to `logs/trading_bot.log`.

## How errors are handled

- If you type something wrong (invalid symbol, missing price for a limit order, negative quantity, etc.) it gets caught before even calling the API, and you get a clear message about what's wrong.
- If Binance itself rejects the order (say, insufficient demo balance), that's caught separately and shown with Binance's actual error code/message.
- If there's a network issue (timeout, no internet, etc.) that's caught too, and shown differently from an API rejection so you know where the problem actually is.

## Assumptions I made

- Only working with USDT-M Futures (not Spot, not Coin-M).
- Uses `https://demo-fapi.binance.com` as the base URL, since Binance retired the old separate testnet.binancefuture.com site and folded futures testing into Demo Trading on the main platform.
- For Limit and Stop orders I used `timeInForce = GTC` (order stays open until cancelled). Didn't expose this as a CLI option since the task didn't ask for it, but it's an easy change in `orders.py` if needed.
- Didn't validate the symbol against Binance's live exchangeInfo endpoint (that would need an extra API call every time) — I just check the format looks right (uppercase letters/numbers). If someone types a symbol that doesn't actually exist, Binance's own API will reject it and that error gets shown properly anyway.
- Didn't handle exact lot size / tick size rounding — left that to Binance's API validation, since that data is symbol-specific and would need to be fetched separately.
- No GUI, just CLI as asked for in the task.

## About the log files

I've added two sample logs in the `logs/` folder (`sample_market_order.log` and `sample_limit_order.log`) just to show what the log format looks like. These aren't from real demo trades though — need to run this with real Demo Trading API keys to place an actual market and limit order and get the real `trading_bot.log` entries.
