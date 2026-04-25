from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from typing import Callable, Dict, Any, Awaitable
from app.database.session import async_session

class DatabaseMiddleware(BaseMiddleware):
    async def __call__(
        self, handler: Callable, event: TelegramObject,  Dict[str, Any]
    ) -> Awaitable[Any]:
        async with async_session() as session:
            data["session"] = session
            return await handler(event, data)