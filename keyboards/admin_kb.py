import time
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def get_admin_panel_kb() -> InlineKeyboardMarkup:
    """Клавиатура админ-панели"""
    # Добавляем timestamp чтобы Telegram не кэшировал клавиатуру
    ts = str(int(time.time() * 1000))[-4:]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Все пользователи (TXT)", callback_data=f"admin_all_users_{ts}")],
        [InlineKeyboardButton(text="🟢 Активные пользователи (TXT)", callback_data=f"admin_active_users_{ts}")],
        [InlineKeyboardButton(text="🔓 Снять ограничение по User ID", callback_data=f"admin_remove_ban_{ts}")],
        [InlineKeyboardButton(text="⛔ Черный список", callback_data=f"admin_blacklist_{ts}")],
    ])
    return kb


def get_blacklist_kb() -> InlineKeyboardMarkup:
    """Клавиатура черного списка"""
    ts = str(int(time.time() * 1000))[-4:]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить в ЧС", callback_data=f"admin_blacklist_add_{ts}")],
        [InlineKeyboardButton(text="➖ Убрать из ЧС", callback_data=f"admin_blacklist_remove_{ts}")],
        [InlineKeyboardButton(text="🔙 Назад в админ-панель", callback_data="admin_back")],
    ])
    return kb


def get_back_to_admin_kb() -> InlineKeyboardMarkup:
    """Клавиатура возврата в админ-панель"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад в админ-панель", callback_data="admin_back")]
    ])
    return kb


def get_admin_main_button_kb() -> ReplyKeyboardMarkup:
    """Главная клавиатура с кнопкой админ-панели (только для владельца)"""
    kb = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🎬 Короткие видео"), KeyboardButton(text="📺 Длинные видео")],
        [KeyboardButton(text="📚 Инструкция"), KeyboardButton(text="💬 Поддержка")],
        [KeyboardButton(text="🔧 Админ панель")]
    ], resize_keyboard=True, persistent=True)
    return kb
