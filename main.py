import asyncio
import logging
from aiohttp import web
from aiogram.webhook.aiohttp_server import setup_application
from app.bot import bot, dp, on_startup, on_shutdown
from app.config import settings


async def main():
    await on_startup()

    app = web.Application()
    webhook_handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    webhook_handler.register(app, path=settings.WEBHOOK_PATH)

    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8000)

    await bot.set_webhook(f"{settings.WEBHOOK_URL}{settings.WEBHOOK_PATH}")
    logging.info(f"Webhook set to {settings.WEBHOOK_URL}{settings.WEBHOOK_PATH}")

    await site.start()
    try:
        await asyncio.Event().wait()
    finally:
        await on_shutdown()
        await bot.delete_webhook()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())