from datetime import datetime, timedelta
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

def services_keyboard(services: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for svc in services:
        builder.button(text=svc.name, callback_data=f"svc:{svc.id}")
    builder.adjust(2)
    return builder.as_markup()

def calendar_keyboard(days: int = 14) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    today = datetime.today()
    for i in range(days):
        d = today + timedelta(days=i)
        builder.button(text=d.strftime("%d.%m (%a)"), callback_data=f"date:{d.strftime('%Y-%m-%d')}")
    builder.adjust(2)
    return builder.as_markup()

def time_keyboard(times: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for t in times:
        builder.button(text=t, callback_data=f"time:{t}")
    builder.adjust(3)
    return builder.as_markup()

def confirmation_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить", callback_data="confirm:yes")
    builder.button(text="❌ Отмена", callback_data="confirm:no")
    builder.adjust(2)
    return builder.as_markup()  