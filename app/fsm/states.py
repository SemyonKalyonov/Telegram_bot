from aiogram.fsm.state import State, StatesGroup

class BookingFlow(StatesGroup):
    choose_service = State()
    choose_date = State()
    choose_time = State()
    enter_contact = State()
    confirmation = State()