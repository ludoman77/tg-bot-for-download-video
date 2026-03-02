from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from keyboards.main_kb import get_main_kb
from keyboards.lang_kb import get_lang_kb
from utils.texts import TEXTS
from database.db import init_db, set_user_lang, get_user, update_user_username, can_make_request
from states.main_states import LangState
import time
import logging

logger = logging.getLogger(__name__)

router = Router()

# Защита от дублирования: {user_id: (timestamp, action)}
_request_cache = {}
CACHE_TTL = 3  # Защита на 3 секунды

def check_duplicate(user_id: int, action: str) -> bool:
    """Проверка на дубликат. Возвращает True если это дубликат."""
    now = time.time()
    if user_id in _request_cache:
        last_time, last_action = _request_cache[user_id]
        if now - last_time < CACHE_TTL and last_action == action:
            return True
    _request_cache[user_id] = (now, action)
    return False

@router.message(CommandStart())
async def start_handler(msg: Message, state: FSMContext):
    logger.info(f"🚀 start: user={msg.from_user.id}")

    if check_duplicate(msg.from_user.id, 'start'):
        logger.info(f"⏱️ start: DUPLICATE IGNORED")
        return

    await init_db()
    # Сохраняем username если есть
    if msg.from_user.username:
        await update_user_username(msg.from_user.id, msg.from_user.username)

    user = await get_user(msg.from_user.id)
    lang = user['lang'] if user else 'ru'
    is_admin = user['is_admin'] if user else False
    
    # Проверка на блокировку (не применяем к админу)
    can_req, is_blocked = await can_make_request(msg.from_user.id)
    if is_blocked and not is_admin:
        texts = TEXTS[lang]
        await msg.answer(texts['blocked'], reply_markup=get_main_kb(lang, msg.from_user.id, is_admin))
        logger.info(f"🚫 start: user blocked")
        return

    texts = TEXTS[lang]
    await msg.answer(texts['welcome'], reply_markup=get_lang_kb())
    await state.set_state(LangState.waiting_lang)
    await state.update_data(lang=lang)
    logger.info(f"✅ start: done")

@router.message(LangState.waiting_lang, F.text == '🇷🇺 Русский')
async def set_lang_ru(msg: Message, state: FSMContext):
    logger.info(f"🇷🇺 lang_ru: user={msg.from_user.id}")

    if check_duplicate(msg.from_user.id, 'lang_ru'):
        logger.info(f"⏱️ lang_ru: DUPLICATE IGNORED")
        return

    lang = 'ru'
    await set_user_lang(msg.from_user.id, lang)
    texts = TEXTS[lang]
    user = await get_user(msg.from_user.id)
    is_admin = user['is_admin'] if user else False
    
    # Проверка на блокировку (не применяем к админу)
    can_req, is_blocked = await can_make_request(msg.from_user.id)
    if is_blocked and not is_admin:
        await msg.answer(texts['blocked'], reply_markup=get_main_kb(lang, msg.from_user.id, is_admin))
        await state.clear()
        logger.info(f"🚫 lang_ru: user blocked")
        return
    
    kb = get_main_kb(lang, msg.from_user.id, is_admin)
    await msg.answer(texts['lang_set'].format(lang=lang), reply_markup=kb)
    await state.clear()
    logger.info(f"✅ lang_ru: done")

@router.message(LangState.waiting_lang, F.text == '🇬🇧 English')
async def set_lang_en(msg: Message, state: FSMContext):
    logger.info(f"🇬🇧 lang_en: user={msg.from_user.id}")

    if check_duplicate(msg.from_user.id, 'lang_en'):
        logger.info(f"⏱️ lang_en: DUPLICATE IGNORED")
        return

    lang = 'en'
    await set_user_lang(msg.from_user.id, lang)
    texts = TEXTS[lang]
    user = await get_user(msg.from_user.id)
    is_admin = user['is_admin'] if user else False
    
    # Проверка на блокировку (не применяем к админу)
    can_req, is_blocked = await can_make_request(msg.from_user.id)
    if is_blocked and not is_admin:
        await msg.answer(texts['blocked'], reply_markup=get_main_kb(lang, msg.from_user.id, is_admin))
        await state.clear()
        logger.info(f"🚫 lang_en: user blocked")
        return
    
    kb = get_main_kb(lang, msg.from_user.id, is_admin)
    await msg.answer(texts['lang_set'].format(lang=lang), reply_markup=kb)
    await state.clear()
    logger.info(f"✅ lang_en: done")
