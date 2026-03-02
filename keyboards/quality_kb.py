from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.texts import QUALITIES

def get_quality_kb(lang: str) -> InlineKeyboardMarkup:
    texts = QUALITIES[lang]
    kb = [
        [InlineKeyboardButton(text=texts['480'], callback_data='quality_480')],
        [InlineKeyboardButton(text=texts['720'], callback_data='quality_720')],
        [InlineKeyboardButton(text=texts['1080'], callback_data='quality_1080')]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)
