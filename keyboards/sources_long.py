from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.texts import SOURCES_LONG

def get_sources_long_kb(lang: str) -> InlineKeyboardMarkup:
    texts = SOURCES_LONG[lang]
    kb = [
        [InlineKeyboardButton(text=texts['vk'], callback_data='long_vk')],
        [InlineKeyboardButton(text=texts['youtube'], callback_data='long_youtube')]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)
