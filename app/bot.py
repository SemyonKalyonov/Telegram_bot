from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
import redis.asyncio as aioredis
import logging
from app.config import settings
from app.database.models import Base
from app.database.session import engine
from app.middlewares.database import DatabaseMiddleware
from app.handlers import booking, admin
from app.services.scheduler import scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

bot = Bot(token=settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)

# Middleware
dp.update.middleware(DatabaseMiddleware())

# Routers
dp.include_router(booking.router)
dp.include_router(admin.router)


# Ошибки / Fallback
@dp.errors()
async def error_handler(event, exception, state):
    logging.error(f"Ошибка в обработчике: {exception}")
    if state:
        await state.clear()
    return True


async def on_startup():
    # Создание таблиц (в продакшене используйте alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Заполнение тестовыми услугами
    from app.database.session import async_session
    from app.database.models import Service
    async with async_session() as session:
        exists = await session.get(Service, 1)
        if not exists:
            session.add_all([
                Service(name="Консультация", duration_min=30),
                Service(name="Стрижка", duration_min=60),
                Service(name="Маникюр", duration_min=90)
            ])
            await session.commit()

    scheduler.start()
    dp.workflow_data["redis"] = redis
    dp.workflow_data["bot"] = bot
    logging.info("Bot started.")


async def on_shutdown():
    scheduler.shutdown(wait=False)
    await redis.aclose()
    await engine.dispose()
    logging.info("Bot stopped.")