# ProductSklad — база знаний

Бот @product_sklad_bot: учёт товаров на складах со сроками годности. Склады с совместным доступом по
инвайт-ссылке, добавление товара по штрихкоду (фото или текст) или вручную, распознавание дат с фото упаковки,
поиск по сроку годности, просмотр в группах и каналах через /sklad.

## Устройство
- `main.py` — запуск aiogram, middleware: `aiogram_middleware` (контекст логов) → `DbSessionMiddleware` (сессия БД).
- `bot/db` — SQLAlchemy async + SQLite (`DATABASE_URL`, по умолчанию `sqlite+aiosqlite:///warehouse.db`, на сервере в `/app/data`).
  Модели: User, Warehouse, WarehouseMember, Product. `_add_missing_columns` досоздаёт новые колонки в старой базе (миграций нет).
  `change_quantity` атомарный.
- `bot/handlers` — start, warehouses, products (добавление/редактирование, FSM в `states.py`), expiry, group.
  Хаб — `common.replace_message` (текст редактирует, фото заменяет новым сообщением).
- Кнопка «🔄 Синк» в личном списке товаров (`ProdCb(action="sync")`, `products.cb_sync`) перечитывает склад из базы — видны товары, добавленные другими участниками; `replace_message` возвращает False, если менять нечего (ответ «Уже актуально»). В группах аналог — 🔄 в `chat_products_kb`.
- `bot/services/barcode.py` — штрихкоды (EAN/UPC, GS1/DataMatrix/«Честный ЗНАК»), поиск в Open Food Facts.
- `bot/services/dates_ocr.py` — RapidOCR (укр/рус), даты изготовления/годности; `warmup` грузит модели при старте.
- FSM в `MemoryStorage` — незаконченные диалоги теряются при перезапуске.

## Деплой
- Стек Portainer `productsklad`, файлы: `/var/lib/docker/volumes/portainer_data/_data/compose/3`, секреты в `stack.env`.
- Том `sklad_data:/app/data` — база `warehouse.db`.
- Dockerfile копирует файлы выборочно (`bot/`, `main.py`); новые файлы в корне нужно добавить в COPY. Поэтому `logsetup.py` лежит в `bot/`.
- Сборка скачивает модели OCR (~20 МБ) с modelscope.cn.

## Логи
- JSON (`bot/logsetup.py`), bot=sklad-bot. При старте строка `OCR готов: [...]` — признак, что модели загрузились.

## Инциденты
- **2026-10-18** — сборка образа упала: `ReadTimeoutError` при скачивании моделей с `cdn-lfs-cn-1.modelscope.cn`.
  Работающий контейнер не пострадал. Решение: повторить сборку (со второй попытки прошла).
  Если повторится часто — кэшировать модели в отдельном образе или скачивать при старте с ретраями.

## Демо-лимиты (2026-12-16)
- `demo.py` (общий для TranscribeBot, PriceBot, ProductSklad, CalCalculator): файл доступа AdminBot теперь содержит `demo` ({enabled, limit}) и `bonus` ({uid: {day, n}}) — бонус только на сегодня. Счётчик бот ведёт сам в `/app/data/demo.json` по суткам Киева (своя формула летнего времени, без tzdata). `Quota.ok`: True — можно, False — лимит исчерпан, None — демо выключено → бот работает по старым правилам.
- Белый список (ALLOWED_IDS + `allowed`) — без лимита. Каждое списание → лог `event: "demo_use"` (user_id, user_name, username, used, limit) — сторож AdminBot показывает расход «📊 Демо сегодня». Исчерпан → `event: "access_request", demo: true` (не чаще раза в 10 мин) → карточка «⏳ Демо-лимит закончился».
- Управление: AdminBot → бот → «Функции» → «🎟 Демо-лимиты»: вкл/выкл, лимит в сутки, «+10 сегодня», «Обнулить», «♾ Безлимит» (= в список «Доступ»). Флаг `demo: true` в bots.json.
- Папка доступов в compose — `${ACCESS_DIR:-./access}`; на сервере ACCESS_DIR прописан в stack.env.
- Здесь: `bot/demo_gate.py` — outer-middleware на сообщения: 1 запрос = 1 сообщение, кнопки бесплатно. Нет файла или демо выключено — бот открыт всем, как раньше. Текущие пользователи склада (564395362, 413753314) занесены в «Доступ», чтобы демо их не касалось. /access смонтирован (compose/3).

## OCR по требованию (2026-12-16)
- RapidOCR больше не прогревается при старте (только при сборке образа — скачать модели): грузится на первом фото (~2 с), `ocr_unloader()` в main.py выгружает после `OCR_IDLE_MINUTES` (10). Простой ~190 МБ вместо ~270.
