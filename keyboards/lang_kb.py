from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_lang_kb() -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text='🇷🇺 Русский'), KeyboardButton(text='🇬🇧 English')]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True, one_time_keyboard=True)
