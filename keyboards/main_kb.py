from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from utils.texts import TEXTS
from config import ADMIN_ID

def get_main_kb(lang: str, user_id: int = 0, is_admin: bool = False) -> ReplyKeyboardMarkup:
    texts = TEXTS[lang]
    kb = [
        [KeyboardButton(text=texts['short_video']), KeyboardButton(text=texts['long_video'])],
        [KeyboardButton(text=texts['instruction']), KeyboardButton(text=texts['support'])]
    ]
    # Добавляем кнопку админ-панели только для владельца или если is_admin=True
    if user_id == ADMIN_ID or is_admin:
        kb.append([KeyboardButton(text="🔧 Админ панель")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True, persistent=True)
