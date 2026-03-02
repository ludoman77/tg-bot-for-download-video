from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from keyboards.sources_long import get_sources_long_kb
from keyboards.quality_kb import get_quality_kb
from keyboards.main_kb import get_main_kb
from utils.texts import TEXTS
from database.db import can_make_request, add_request, get_user
from states.main_states import LongState
from utils.video_processor import process_download
import asyncio
import time
import logging

logger = logging.getLogger(__name__)

router = Router()

# Защита от дублирования: {user_id: (timestamp, message_text)}
_request_cache = {}
CACHE_TTL = 1  # Защита на 1 секунду

# Глобальная ссылка на бота (устанавливается в main.py)
bot_instance: Bot = None

def set_bot(bot: Bot):
    """Установить глобальную ссылку на бота"""
    global bot_instance
    bot_instance = bot

@router.message(F.text.in_([TEXTS['ru']['long_video'], TEXTS['en']['long_video']]))
async def long_start(msg: Message, state: FSMContext):
    logger.info(f"🎥 long_start: user={msg.from_user.id}, text={msg.text}")

    # Проверка на дубликат
    now = time.time()
    cache_key = msg.from_user.id
    if cache_key in _request_cache:
        last_time, last_text = _request_cache[cache_key]
        if now - last_time < CACHE_TTL and last_text == msg.text:
            logger.info(f"⏱️ long_start: DUPLICATE IGNORED (diff={now - last_time:.2f}s)")
            return
    _request_cache[cache_key] = (now, msg.text)
    logger.info(f"✅ long_start: duplicate check passed")

    user = await get_user(msg.from_user.id)
    lang = user['lang'] if user else 'ru'
    texts = TEXTS[lang]
    is_admin = user['is_admin'] if user else False

    can_request, is_blocked = await can_make_request(msg.from_user.id)
    logger.info(f"📊 can_request={can_request}, is_blocked={is_blocked}")

    if is_blocked:
        logger.info(f"🚫 long_start: user blocked")
        await msg.answer(texts['blocked'], reply_markup=get_main_kb(lang, msg.from_user.id, is_admin))
        return

    if not can_request:
        logger.info(f"🚫 long_start: limit reached")
        await msg.answer(texts['limit_reached'], reply_markup=get_main_kb(lang, msg.from_user.id, is_admin))
        return

    logger.info(f"📤 long_start: sending menu")
    await msg.answer(texts['choose_source_long'], reply_markup=get_sources_long_kb(lang))
    await state.set_state(LongState.waiting_source)
    await state.update_data(is_short=False, lang=lang)
    logger.info(f"✅ long_start: done")


@router.callback_query(F.data.startswith('long_'))
async def long_source_selected(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора источника для длинного видео"""
    logger.info(f"🎥 long_source_selected: user={callback.from_user.id}, data={callback.data}")

    source = callback.data.replace('long_', '')
    user_data = await state.get_data()
    lang = user_data.get('lang', 'ru')
    texts = TEXTS[lang]
    user = await get_user(callback.from_user.id)
    is_admin = user['is_admin'] if user else False

    # Сохраняем выбранный источник
    await state.update_data(source=source)

    # Запрашиваем качество
    await callback.message.edit_text(
        texts['choose_quality'],
        reply_markup=get_quality_kb(lang)
    )
    await state.set_state(LongState.waiting_quality)
    logger.info(f"✅ long_source_selected: done")


@router.callback_query(F.data.startswith('quality_'))
async def long_quality_selected(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора качества для длинного видео"""
    logger.info(f"🎥 long_quality_selected: user={callback.from_user.id}, data={callback.data}")

    quality = callback.data.replace('quality_', '')
    user_data = await state.get_data()
    lang = user_data.get('lang', 'ru')
    texts = TEXTS[lang]

    # Сохраняем качество
    await state.update_data(quality=quality)

    # Запрашиваем ссылку
    await callback.message.edit_text(
        texts['send_link']
    )
    await state.set_state(LongState.waiting_link)
    logger.info(f"✅ long_quality_selected: done")


@router.message(LongState.waiting_link)
async def long_link_received(msg: Message, state: FSMContext):
    """Обработка полученной ссылки для длинного видео"""
    logger.info(f"🎥 long_link_received: user={msg.from_user.id}, link={msg.text}")

    user_data = await state.get_data()
    lang = user_data.get('lang', 'ru')
    source = user_data.get('source')
    quality = user_data.get('quality')
    is_short = user_data.get('is_short', False)
    texts = TEXTS[lang]
    user = await get_user(msg.from_user.id)
    is_admin = user['is_admin'] if user else False

    # Проверяем лимиты
    can_request, is_blocked = await can_make_request(msg.from_user.id)
    if is_blocked:
        await msg.answer(texts['blocked'], reply_markup=get_main_kb(lang, msg.from_user.id, is_admin))
        await state.clear()
        return

    if not can_request:
        await msg.answer(texts['limit_reached'], reply_markup=get_main_kb(lang, msg.from_user.id, is_admin))
        await state.clear()
        return

    # Увеличиваем счетчик запросов
    await add_request(msg.from_user.id)

    # Отправляем сообщение о начале обработки
    processing_msg = await msg.answer("⏳ Обрабатываю...")

    try:
        # Запускаем процесс скачивания
        data = {'quality': quality, 'source': source}
        await process_download(
            msg.from_user.id,
            msg.text,
            data,
            bot_instance,
            lang,
            is_short
        )
        logger.info(f"✅ long_link_received: download completed")
    except Exception as e:
        logger.error(f"❌ long_link_received: {e}", exc_info=True)
        await msg.answer("❌ Ошибка при скачивании. Попробуйте другую ссылку.")
    finally:
        await state.clear()
        # Удаляем сообщение о обработке
        try:
            await processing_msg.delete()
        except:
            pass
