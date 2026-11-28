"""Telegram security filters and middleware for administrative authorization."""

import logging
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.filters import Filter
from aiogram.types import CallbackQuery, Message, TelegramObject
from src.config import get_settings

logger = logging.getLogger(__name__)


class IsAdminFilter(Filter):
    """Filter to ensure incoming events originate exclusively from the authorized administrator."""

    async def __call__(self, event: TelegramObject) -> bool:
        settings = get_settings()
        user = getattr(event, "from_user", None)
        if not user:
            return False
        return user.id == settings.telegram_admin_chat_id


class AdminSecurityMiddleware(BaseMiddleware):
    """Outer middleware enforcing single-administrator access restriction."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        settings = get_settings()
        user = getattr(event, "from_user", None)

        if not user or user.id != settings.telegram_admin_chat_id:
            user_id = user.id if user else "Unknown"
            logger.warning("Unauthorized access attempt rejected from user id: %s", user_id)
            if isinstance(event, Message):
                await event.answer("Bu bota yalnizca yetkili isletme sahibi erisebilir.")
            elif isinstance(event, CallbackQuery):
                await event.answer("Yetkisiz erisim engellendi.", show_alert=True)
            return None

        return await handler(event, data)
