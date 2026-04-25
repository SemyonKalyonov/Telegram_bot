from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
import logging
from aiogram import Bot

scheduler = AsyncIOScheduler()
logger = logging.getLogger(__name__)

async def send_reminder(bot: Bot, booking_id: int, hours_before: int):
    # В реальном проекте здесь будет запрос к БД по ID и отправка сообщения
    logger.info(f"Напоминание за {hours_before}ч для бронирования #{booking_id}")
    try:
        await bot.send_message(
            chat_id=123456789, # Замените на динамический user_id из БД
            text="⏰ Напоминание: Ваша запись через несколько часов."
        )
    except Exception as e:
        logger.error(f"Ошибка отправки напоминания: {e}")

def schedule_reminders(bot: Bot, booking_id: int, slot_dt: datetime):
    triggers = [slot_dt - timedelta(hours=24), slot_dt - timedelta(hours=1)]
    for trigger_time in triggers:
        if trigger_time > datetime.utcnow():
            hours = 24 if trigger_time == slot_dt - timedelta(hours=24) else 1
            scheduler.add_job(
                send_reminder,
                "date",
                run_date=trigger_time,
                args=[bot, booking_id, hours],
                id=f"rem_{booking_id}_{hours}h"
            )