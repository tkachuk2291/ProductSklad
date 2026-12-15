"""Demo quota for ProductSklad: users outside the AdminBot whitelist get a few messages a day."""
import logging
import os
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message

from . import demo

log = logging.getLogger(__name__)

ACCESS_FILE = Path(os.getenv("ACCESS_FILE", "/access/ProductSklad.json"))
OWNERS = {int(x) for x in os.getenv("ALLOWED_IDS", "").replace(" ", "").split(",") if x.isdigit()}
DEMO = demo.Demo(ACCESS_FILE, Path(os.getenv("DATA_DIR", "/app/data")) / "demo.json", OWNERS)
ASK_EVERY = 600
_asked: dict[int, float] = {}


class DemoMiddleware(BaseMiddleware):
    """Counts every message of a demo user; button presses are free. Off in AdminBot = bot works as before."""

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        user = event.from_user
        if user is None or user.is_bot:
            return await handler(event, data)
        quota = DEMO.check(user.id)
        if quota.ok is None or quota.unlimited:
            return await handler(event, data)
        if quota.ok:
            log.info("Demo request", extra=demo.log_fields(user.id, user.full_name, user.username or "", quota))
            return await handler(event, data)
        if time.time() - _asked.get(user.id, 0) > ASK_EVERY:
            _asked[user.id] = time.time()
            log.info("Demo quota is over", extra={"event": "access_request", "demo": True, "user_id": user.id,
                                                  "user_name": user.full_name, "username": user.username or ""})
            await event.answer(demo.exhausted_text(quota, "ru"))
        return None
