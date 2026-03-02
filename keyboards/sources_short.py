from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.texts import SOURCES_SHORT

def get_sources_short_kb(lang: str) -> InlineKeyboardMarkup:
    texts = SOURCES_SHORT[lang]
    kb = [
        [InlineKeyboardButton(text=texts['tiktok'], callback_data='short_tiktok')],
        [InlineKeyboardButton(text=texts['yt_shorts'], callback_data='short_yt_shorts')],
        [InlineKeyboardButton(text=texts['ig_reels'], callback_data='short_ig_reels')]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)
