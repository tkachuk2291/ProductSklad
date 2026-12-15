# ProductSklad

Telegram bot for tracking products in warehouses with expiry dates. Warehouses can be shared with other people through an invite link.

**Try it:** [@product_sklad_bot](https://t.me/product_sklad_bot) — create a warehouse and add a product by barcode photo. Demo mode gives new users a limited number of messages a day.

## Features

- **Warehouses** with shared access via invite link.
- **Add a product** by barcode (photo or text) or manually. Barcodes are decoded locally (EAN/UPC, GS1 and DataMatrix codes) and product data is looked up in Open Food Facts.
- **Expiry dates from a photo.** Local OCR (RapidOCR with a Ukrainian/Russian model, no external API) reads production and expiry dates from the package photo.
- **Expiry search:** expired items, items expiring soon, or items expiring by a chosen date.
- **Quantity** changes with +/- buttons (atomic updates), edit and delete.
- **Groups and channels:** `/sklad` shows a warehouse inside a group or channel.

Commands: `/add`, `/items`, `/expiry`, `/sklad`.

## Stack

Python 3.12, aiogram 3 (FSM, callback factories, middlewares), SQLAlchemy 2 (async) + SQLite (aiosqlite), zxing-cpp, RapidOCR + onnxruntime, Pillow, numpy, aiohttp, Docker Compose.

## Run

1. Create a bot with @BotFather.
2. Copy `.env.example` to `.env`:

   | Variable | Purpose |
   | --- | --- |
   | `BOT_TOKEN` | Telegram bot token |
   | `DATABASE_URL` | default `sqlite+aiosqlite:///warehouse.db` |
   | `PAGE_SIZE` | items per page, default 10 |
   | `ALLOWED_IDS` | Telegram ids with unlimited access |
   | `ACCESS_DIR` | folder with `ProductSklad.json` (whitelist and demo limits), default `./access` |

3. Start:

   ```bash
   pip install -r requirements.txt
   python main.py
   ```

   or with Docker: `docker compose --env-file .env up -d --build` (the database lives in the `sklad_data` volume).

## Access and demo limits

Optional file `access/ProductSklad.json` (on the author's server AdminBot writes it from its Mini App):

```json
{"allowed": [123456789], "denied": [], "demo": {"enabled": true, "limit": 10}, "bonus": {}}
```

- `ALLOWED_IDS` and `allowed` — no limits.
- `demo.enabled: true` — everyone else may send `limit` messages a day (Kyiv time); button presses are free.
  After that the bot answers "the demo limit for today is over" and the owner gets a request for unlimited access.
- `bonus` — extra messages for today: `{"123456789": {"day": "2026-12-16", "n": 10}}`.
- No file or `demo.enabled: false` — the bot is open to everyone, as before.

The OCR models are downloaded on the first build or start. There are no database migrations: new columns are added on startup (`_add_missing_columns`). Dialog state is kept in memory, so unfinished dialogs are lost on restart.

## Project layout

```
main.py              entry point, middlewares
bot/config.py        settings
bot/db/              SQLAlchemy models, repository, session
bot/handlers/        start, warehouses, products, expiry, group
bot/services/        barcode.py (barcode + Open Food Facts), dates_ocr.py (date OCR)
bot/demo_gate.py     demo quota middleware, bot/demo.py — daily counter
bot/states.py        FSM states
bot/keyboards.py     inline keyboards and callback data
```
