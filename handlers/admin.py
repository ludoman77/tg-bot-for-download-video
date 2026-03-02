import time
import logging
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.types import FSInputFile as AiogramFSInputFile
from aiogram.filters import Command
from database.db import get_stats, get_user, get_user_by_username, get_all_users, get_username, get_active_users, ban_user, unban_user, reset_user_ban
from config import ADMIN_ID
from keyboards.admin_kb import get_admin_panel_kb, get_blacklist_kb
from utils.texts import TEXTS

logger = logging.getLogger(__name__)

router = Router()

# Глобальное хранилище для состояния админ-панели
admin_states = {}

# Защита от дублирования: {user_id: (timestamp, action)}
_request_cache = {}
CACHE_TTL = 3  # Защита на 3 секунды

# Кнопки главного меню которые нужно игнорировать
MAIN_MENU_BUTTONS = [
    TEXTS['ru']['short_video'], TEXTS['en']['short_video'],
    TEXTS['ru']['long_video'], TEXTS['en']['long_video'],
    TEXTS['ru']['instruction'], TEXTS['en']['instruction'],
    TEXTS['ru']['support'], TEXTS['en']['support'],
    "🔧 Админ панель"
]


def check_duplicate(user_id: int, action: str) -> bool:
    """Проверка на дубликат. Возвращает True если это дубликат."""
    now = time.time()
    if user_id in _request_cache:
        last_time, last_action = _request_cache[user_id]
        if now - last_time < CACHE_TTL and last_action == action:
            return True
    _request_cache[user_id] = (now, action)
    return False


@router.message(Command('admin'))
async def admin_panel(msg: Message):
    """Открыть админ-панель по команде"""
    logger.info(f"🔧 admin command: user={msg.from_user.id}")
    
    if msg.from_user.id != ADMIN_ID:
        logger.info(f"🚫 admin command: ACCESS DENIED")
        await msg.answer("❌ У вас нет доступа к админ-панели")
        return
    
    if check_duplicate(msg.from_user.id, 'admin_panel'):
        logger.info(f"⏱️ admin command: DUPLICATE IGNORED")
        return

    stats = await get_stats()
    await msg.answer(
        f"🔧 <b>Админ панель</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"• Пользователей: {stats['users']}\n"
        f"• Всего запросов: {stats['total_requests']}\n\n"
        f"Выберите действие:",
        reply_markup=get_admin_panel_kb(),
        parse_mode="HTML"
    )
    logger.info(f"✅ admin command: done")


@router.message(F.text == "🔧 Админ панель")
async def admin_panel_button(msg: Message):
    """Обработчик кнопки админ-панели"""
    logger.info(f"🔧 admin button: user={msg.from_user.id}")
    
    if msg.from_user.id != ADMIN_ID:
        logger.info(f"🚫 admin button: ACCESS DENIED")
        await msg.answer("❌ У вас нет доступа к админ-панели")
        return
    
    if check_duplicate(msg.from_user.id, 'admin_button'):
        logger.info(f"⏱️ admin button: DUPLICATE IGNORED")
        return

    # Сбрасываем состояние
    if msg.from_user.id in admin_states:
        del admin_states[msg.from_user.id]

    stats = await get_stats()
    await msg.answer(
        f"🔧 <b>Админ панель</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"• Пользователей: {stats['users']}\n"
        f"• Всего запросов: {stats['total_requests']}\n\n"
        f"Выберите действие:",
        reply_markup=get_admin_panel_kb(),
        parse_mode="HTML"
    )
    logger.info(f"✅ admin button: done")


@router.callback_query(F.data.startswith("admin_back"))
async def admin_back(callback: CallbackQuery):
    """Вернуться в админ-панель"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return

    stats = await get_stats()
    await callback.message.edit_text(
        f"🔧 <b>Админ панель</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"• Пользователей: {stats['users']}\n"
        f"• Всего запросов: {stats['total_requests']}\n\n"
        f"Выберите действие:",
        reply_markup=get_admin_panel_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("admin_all_users"))
async def admin_all_users(callback: CallbackQuery, bot: Bot):
    """Отправить TXT файл со всеми пользователями"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return

    users = await get_all_users()
    if not users:
        await callback.answer("❌ Нет пользователей", show_alert=True)
        return

    # Формируем содержимое TXT файла
    text = "👥 ВСЕ ПОЛЬЗОВАТЕЛИ БОТА\n"
    text += f"Дата формирования: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
    text += f"Всего пользователей: {len(users)}\n"
    text += "=" * 50 + "\n\n"

    for i, user in enumerate(users, 1):
        username_str = f"@{user['username']}" if user['username'] else "нет username"
        blocked_str = " ⛔ ЗАБЛОКИРОВАН" if user['is_blocked'] else ""
        text += f"{i}. User ID: {user['user_id']} | Username: {username_str} | Запросов: {user['requests_count']} | Язык: {user['lang']}{blocked_str}\n"

    # Сохраняем файл
    filename = f"downloads/all_users_{int(time.time())}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(text)

    # Отправляем файл
    input_file = AiogramFSInputFile(filename)
    await bot.send_document(
        chat_id=callback.from_user.id,
        document=input_file,
        caption=f"📄 Список всех пользователей ({len(users)} чел.)"
    )

    await callback.answer("✅ Файл отправлен!")


@router.callback_query(F.data.startswith("admin_active_users"))
async def admin_active_users(callback: CallbackQuery, bot: Bot):
    """Отправить TXT файл с активными пользователями"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return

    users = await get_active_users()
    if not users:
        await callback.answer("❌ Нет активных пользователей", show_alert=True)
        return

    # Формируем содержимое TXT файла
    text = "🟢 АКТИВНЫЕ ПОЛЬЗОВАТЕЛИ (онлайн)\n"
    text += f"Дата формирования: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
    text += f"Всего активных: {len(users)}\n"
    text += "=" * 50 + "\n\n"

    for i, user in enumerate(users, 1):
        username_str = f"@{user['username']}" if user['username'] else "нет username"
        blocked_str = " ⛔ ЗАБЛОКИРОВАН" if user['is_blocked'] else ""
        text += f"{i}. User ID: {user['user_id']} | Username: {username_str}{blocked_str}\n"

    # Сохраняем файл
    filename = f"downloads/active_users_{int(time.time())}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(text)

    # Отправляем файл
    input_file = AiogramFSInputFile(filename)
    await bot.send_document(
        chat_id=callback.from_user.id,
        document=input_file,
        caption=f"📄 Активные пользователи ({len(users)} чел.)"
    )

    await callback.answer("✅ Файл отправлен!")


@router.callback_query(F.data.startswith("admin_remove_ban"))
async def admin_remove_ban_start(callback: CallbackQuery):
    """Начать процесс снятия ограничения"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return

    admin_states[callback.from_user.id] = 'waiting_for_user_id'
    await callback.message.edit_text(
        "🔓 <b>Снятие ограничения</b>\n\n"
        "Отправьте User ID пользователя, которому нужно снять ограничение.\n\n"
        "Для отмены отправьте /cancel",
        parse_mode="HTML",
        reply_markup=get_admin_panel_kb()
    )


@router.callback_query(F.data.startswith("admin_blacklist_add"))
async def admin_blacklist_add_start(callback: CallbackQuery):
    """Начать процесс добавления в черный список"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return

    admin_states[callback.from_user.id] = 'waiting_for_blacklist_add'
    await callback.message.edit_text(
        "⛔ <b>Добавление в черный список</b>\n\n"
        "Отправьте User ID пользователя, которого нужно заблокировать.\n\n"
        "Для отмены отправьте /cancel",
        parse_mode="HTML",
        reply_markup=get_admin_panel_kb()
    )


@router.callback_query(F.data.startswith("admin_blacklist_remove"))
async def admin_blacklist_remove_start(callback: CallbackQuery):
    """Начать процесс удаления из черного списка"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return

    admin_states[callback.from_user.id] = 'waiting_for_blacklist_remove'
    await callback.message.edit_text(
        "✅ <b>Удаление из черного списка</b>\n\n"
        "Отправьте User ID пользователя, которого нужно разблокировать.\n\n"
        "Для отмены отправьте /cancel",
        parse_mode="HTML",
        reply_markup=get_admin_panel_kb()
    )


@router.callback_query(F.data.startswith("admin_blacklist"))
async def admin_blacklist(callback: CallbackQuery):
    """Меню черного списка"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return

    await callback.message.edit_text(
        "⛔ <b>Черный список</b>\n\n"
        "Выберите действие:",
        parse_mode="HTML",
        reply_markup=get_blacklist_kb()
    )


@router.message(F.text == "/cancel")
async def cancel_command(msg: Message):
    """Отмена текущего действия"""
    if msg.from_user.id not in admin_states:
        return

    del admin_states[msg.from_user.id]

    stats = await get_stats()
    await msg.answer(
        f"✅ Действие отменено\n\n"
        f"🔧 <b>Админ панель</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"• Пользователей: {stats['users']}\n"
        f"• Всего запросов: {stats['total_requests']}\n\n"
        f"Выберите действие:",
        reply_markup=get_admin_panel_kb(),
        parse_mode="HTML"
    )


@router.message(F.text.regexp(r'^\d+$'))
async def handle_user_id_for_actions(msg: Message):
    """Обработка User ID для снятия ограничения/черного списка/увеличения запросов"""
    logger.info(f"handle_user_id_for_actions: user={msg.from_user.id}, text={msg.text}, states={admin_states.get(msg.from_user.id)}")
    
    # Игнорируем кнопки главного меню
    if msg.text in MAIN_MENU_BUTTONS:
        logger.info(f"Ignored main menu button: {msg.text}")
        return

    if msg.from_user.id not in admin_states:
        logger.info(f"User not in admin_states")
        return

    state = admin_states.get(msg.from_user.id)
    logger.info(f"Current state: {state}")
    
    user_id = int(msg.text)

    # Проверяем, существует ли пользователь
    user = await get_user(user_id)
    if not user:
        await msg.answer(f"❌ Пользователь с ID {user_id} не найден")
        return

    username = await get_username(user_id)
    username_str = f"@{username}" if username else ""

    if state == 'waiting_for_user_id':
        await reset_user_ban(user_id)
        message_text = f"✅ Ограничение снято!\n\nUser ID: {user_id}\nUsername: {username_str}"
    elif state == 'waiting_for_blacklist_add':
        await ban_user(user_id)
        message_text = f"⛔ Добавлен в ЧС!\n\nUser ID: {user_id}\nUsername: {username_str}"
    elif state == 'waiting_for_blacklist_remove':
        await unban_user(user_id)
        message_text = f"✅ Разблокирован!\n\nUser ID: {user_id}\nUsername: {username_str}"
    else:
        logger.info(f"Unknown state: {state}")
        return

    del admin_states[msg.from_user.id]

    stats = await get_stats()
    await msg.answer(
        f"{message_text}\n\n"
        f"🔧 <b>Админ панель</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"• Пользователей: {stats['users']}\n"
        f"• Всего запросов: {stats['total_requests']}\n\n"
        f"Выберите действие:",
        reply_markup=get_admin_panel_kb(),
        parse_mode="HTML"
    )
