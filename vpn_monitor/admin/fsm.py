from aiogram.fsm.state import State, StatesGroup


class AdminSearch(StatesGroup):
    waiting_for_query = State()
    waiting_for_traffic_limit = State()
    waiting_for_expiry_date = State()
    waiting_for_expiry_days = State()
    waiting_for_new_expiry = State()
    waiting_for_new_comment = State()
    waiting_for_payment = State()
