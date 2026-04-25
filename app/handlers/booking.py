from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from datetime import datetime
from sqlalchemy import select
from app.fsm.states import BookingFlow
from app.keyboards.booking_kb import services_keyboard, calendar_keyboard, time_keyboard, confirmation_keyboard
from app.database.models import Service, Booking
from app.services.slot_manager import get_available_times, lock_slot, unlock_slot
import logging

router = Router()
logger = logging.getLogger(__name__)


@router.message(F.text.lower() == "записаться")
async def cmd_start_booking(message: Message, state: FSMContext, session):
    services = (await session.execute(select(Service))).scalars().all()
    if not services:
        await message.answer("Услуги временно не доступны. Попробуйте позже.")
        return
    await state.set_state(BookingFlow.choose_service)
    await message.answer("📋 Выберите услугу:", reply_markup=services_keyboard(services))


@router.callback_query(F.data.startswith("svc:"), BookingFlow.choose_service)
async def cb_service(cb: CallbackQuery, state: FSMContext):
    await state.update_data(service_id=int(cb.data.split(":")[1]))
    await cb.message.edit_text("📅 Выберите дату записи (ближайшие 14 дней):", reply_markup=calendar_keyboard())
    await state.set_state(BookingFlow.choose_date)
    await cb.answer()


@router.callback_query(F.data.startswith("date:"), BookingFlow.choose_date)
async def cb_date(cb: CallbackQuery, state: FSMContext, redis):
    date_str = cb.data.split(":")[1]
    await state.update_data(date=date_str)
    await cb.message.edit_text("⏰ Доступные слоты:", reply_markup=time_keyboard(["..."]))
    await state.set_state(BookingFlow.choose_time)
    await cb.answer()

    times = await get_available_times(date_str, redis)
    if not times:
        await cb.message.answer("На эту дату нет свободных мест. Выберите другую.")
        return
    await cb.message.edit_text(f"📅 {date_str}\n⏰ Выберите время:", reply_markup=time_keyboard(times))


@router.callback_query(F.data.startswith("time:"), BookingFlow.choose_time)
async def cb_time(cb: CallbackQuery, state: FSMContext, redis):
    time_str = cb.data.split(":")[1]
    date_str = (await state.get_data())["date"]
    await state.update_data(time=time_str)
    await lock_slot(date_str, time_str, redis)
    await cb.message.edit_text("📞 Введите контактный телефон или Telegram для связи:")
    await state.set_state(BookingFlow.enter_contact)
    await cb.answer()


@router.message(BookingFlow.enter_contact)
async def msg_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await message.answer("✅ Проверьте данные и подтвердите запись:", reply_markup=confirmation_keyboard())
    await state.set_state(BookingFlow.confirmation)


@router.callback_query(F.data == "confirm:yes", BookingFlow.confirmation)
async def cb_confirm(cb: CallbackQuery, state: FSMContext, session, redis, bot):
    data = await state.get_data()
    slot_dt = datetime.strptime(f"{data['date']} {data['time']}", "%Y-%m-%d %H:%M")

    new_booking = Booking(
        user_id=cb.from_user.id,
        user_name=cb.from_user.full_name,
        service_id=data["service_id"],
        slot_datetime=slot_dt,
        contact=data["contact"],
        status="confirmed"
    )
    session.add(new_booking)
    await session.commit()

    from app.services.scheduler import schedule_reminders
    schedule_reminders(bot, new_booking.id, slot_dt)

    await unlock_slot(data["date"], data["time"], redis)
    await cb.message.edit_text("🎉 Запись успешно создана! Мы напомним вам за 24ч и 1ч.")
    await state.clear()
    await cb.answer()


@router.callback_query(F.data == "confirm:no", BookingFlow.confirmation)
async def cb_cancel(cb: CallbackQuery, state: FSMContext, redis):
    data = await state.get_data()
    await unlock_slot(data["date"], data["time"], redis)
    await cb.message.edit_text("❌ Запись отменена.")
    await state.clear()
    await cb.answer()