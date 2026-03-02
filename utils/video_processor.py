import asyncio
import os
import logging
from aiogram.types import FSInputFile
from utils.downloader import get_video_info, download_video
from utils.texts import TEXTS
from utils.cleaner import delete_after
from config import SHORT_VIDEO_MAX_DURATION, LONG_VIDEO_MAX_DURATION

logger = logging.getLogger(__name__)


async def process_download(user_id: int, url: str, data: dict, bot, lang: str, is_short: bool):
    texts = TEXTS[lang]
    try:
        logger.info(f"Starting download for user {user_id}, URL: {url}, is_short={is_short}")
        await bot.send_message(user_id, texts['downloading'])

        logger.info(f"Getting video info for: {url}")
        try:
            # Увеличиваем таймаут до 120 секунд и добавляем повторные попытки
            for attempt in range(3):
                try:
                    info = await asyncio.wait_for(get_video_info(url), timeout=120)
                    if info:
                        break
                except asyncio.TimeoutError:
                    if attempt < 2:
                        logger.warning(f"Timeout getting video info (attempt {attempt+1}/3), retrying...")
                        await asyncio.sleep(2)
                    else:
                        raise
            else:
                info = None
        except asyncio.TimeoutError:
            logger.error(f"Timeout getting video info for {url}")
            await bot.send_message(user_id, '⏱️ Превышено время получения информации о видео.\n\nВозможно:\n• Проблемы с интернет-соединением\n• Требуется VPN для доступа к YouTube\n• Сервер перегружен')
            return

        if not info:
            logger.warning(f"No video info for: {url}")
            await bot.send_message(user_id, texts['no_video'] + '\n\n⚠️ Проверьте интернет-соединение или используйте VPN.\nВозможно сервер не отвечает - попробуйте позже')
            return

        logger.info(f"Video info: duration={info['duration']}, title={info['title']}")

        if is_short and info['duration'] > SHORT_VIDEO_MAX_DURATION:
            await bot.send_message(user_id, texts['wrong_type_short'])
            return

        if not is_short and info['duration'] > LONG_VIDEO_MAX_DURATION:
            await bot.send_message(user_id, '⚠️ Видео слишком длинное. Максимум 60 минут.')
            return

        if not is_short and info['duration'] > 600:
            await bot.send_message(user_id, texts['long_warning'])
            # Не прерываем, просто предупреждаем

        logger.info(f"Downloading video with quality: {data.get('quality', 'best')}")
        # Pass video_info to download_video to avoid re-fetching
        download_timeout = 1800 if not is_short else 300  # 30 минут для длинных, 5 для коротких
        try:
            file_path = await asyncio.wait_for(
                download_video(url, data['quality'], is_short, user_id, video_info=info),
                timeout=download_timeout
            )
        except asyncio.TimeoutError:
            logger.error(f"Download timeout for user {user_id}")
            await bot.send_message(user_id, '⏱️ Превышено время скачивания. Попробуйте другое качество или ссылку.')
            return

        if not file_path or not os.path.exists(file_path):
            logger.warning(f"Download failed or file not found: {file_path}")
            await bot.send_message(user_id, texts['no_video'] + '\n\n⚠️ Проверьте интернет-соединение или используйте VPN.\nВозможно сервер не отвечает - попробуйте позже')
            return

        logger.info(f"Video downloaded: {file_path}")
        await bot.send_message(user_id, texts['uploading'])

        # Получаем размеры видео для правильной ориентации
        try:
            import subprocess
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                 '-show_entries', 'stream=width,height', '-of', 'json', file_path],
                capture_output=True, text=True, timeout=10
            )
            video_info = subprocess.loads(result.stdout)
            width = int(video_info['streams'][0]['width'])
            height = int(video_info['streams'][0]['height'])
            logger.info(f"Video dimensions: {width}x{height}")
        except Exception as e:
            logger.warning(f"Could not get video dimensions: {e}")
            width = height = 0

        # Use FSInputFile for aiogram 3.x с указанием размеров
        video_file = FSInputFile(file_path)
        logger.info(f"Sending video to user {user_id}")
        
        # Отправляем видео с указанием размеров для правильной ориентации
        await bot.send_video(
            user_id,
            video_file,
            width=width if width > 0 else None,
            height=height if height > 0 else None,
            supports_streaming=True
        )

        logger.info(f"Video sent to user {user_id}")
        asyncio.create_task(delete_after(file_path))

    except asyncio.TimeoutError as e:
        logger.error(f"Timeout error in process_download: {e}", exc_info=True)
        await bot.send_message(user_id, '⏱️ Превышено время операции. Попробуйте позже.')
    except Exception as e:
        logger.error(f"Error in process_download: {e}", exc_info=True)
        await bot.send_message(user_id, texts['error'].format(error=str(e)))
