from aiogram.fsm.state import State, StatesGroup

class LangState(StatesGroup):
    waiting_lang = State()

class ShortState(StatesGroup):
    waiting_source = State()
    waiting_link = State()

class LongState(StatesGroup):
    waiting_source = State()
    waiting_quality = State()
    waiting_link = State()
