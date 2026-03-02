from aiogram import Router, F
from aiogram.types import Message
from keyboards.main_kb import get_main_kb
from utils.texts import TEXTS
from database.db import get_user
import logging
import time

logger = logging.getLogger(__name__)

router = Router()

# Импортируем admin_states из admin модуля для проверки состояния
from handlers.admin import admin_states

# Защита от дублирования: {user_id: (timestamp, message_text)}
_request_cache = {}
CACHE_TTL = 3  # Защита на 3 секунды

@router.message(F.text.in_([TEXTS['ru']['instruction'], TEXTS['en']['instruction']]))
async def instruction(msg: Message):
    logger.info(f"📖 instruction: user={msg.from_user.id}, text={msg.text}")
    
    # Игнорируем если пользователь в состоянии админ-панели
    if msg.from_user.id in admin_states:
        logger.info(f"⏱️ instruction: IGNORED (user in admin state)")
        return
    
    # Проверка на дубликат
    now = time.time()
    cache_key = msg.from_user.id
    if cache_key in _request_cache:
        last_time, last_text = _request_cache[cache_key]
        if now - last_time < CACHE_TTL and last_text == msg.text:
            logger.info(f"⏱️ instruction: DUPLICATE IGNORED (diff={now - last_time:.2f}s)")
            return
    _request_cache[cache_key] = (now, msg.text)
    logger.info(f"✅ instruction: duplicate check passed")
        
    user = await get_user(msg.from_user.id)
    lang = user['lang'] if user else 'ru'
    texts = TEXTS[lang]
    is_admin = user['is_admin'] if user else False
    kb = get_main_kb(lang, msg.from_user.id, is_admin)
    
    logger.info(f"📤 instruction: sending response")
    await msg.answer(texts['instruction_text'], reply_markup=kb)
    logger.info(f"✅ instruction: done")
