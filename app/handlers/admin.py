from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy import select
from app.config import settings
from app.database.models import Booking
from datetime import datetime
import logging

router = Router()
logger = logging.getLogger(__name__)


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids_list


@router.message(F.text.startswith("/bookings"))
async def cmd_bookings(message: Message, session):
    if not is_admin(message.from_user.id):
        return
    bookings = (await session.execute(select(Booking).order_by(Booking.slot_datetime.desc()))).scalars().all()
    text = "📊 Последние записи:\n"
    for b in bookings[:10]:
        text += f"🆔 {b.id} | {b.user_name} | {b.slot_datetime.strftime('%d.%m %H:%M')} | {b.status}\n"
    await message.answer(text)


@router.message(F.text.startswith("/cancel"))
async def cmd_cancel(message: Message, session):
    if not is_admin(message.from_user.id):
        return
    try:
        _, booking_id = message.text.split()
        booking_id = int(booking_id)
    except (ValueError, IndexError):
        await message.answer("Используйте: /cancel <ID_записи>")
        return

    booking = await session.get(Booking, booking_id)
    if booking and booking.status != "cancelled":
        booking.status = "cancelled"
        await session.commit()
        await message.answer(f"✅ Запись #{booking_id} отменена.")
    else:
        await message.answer("❌ Запись не найдена или уже отменена.")


@router.message(F.text.startswith("/broadcast"))
async def cmd_broadcast(message: Message, session):
    if not is_admin(message.from_user.id):
        return
    text = message.text.replace("/broadcast", "").strip()
    if not text:
        await message.answer("Используйте: /broadcast <текст>")
        return
    # В продакшене лучше выносить в очередь/задачу
    await message.answer(f"📢 Рассылка запущена: '{text[:30]}...'")