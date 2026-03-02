import yt_dlp
import asyncio
from pathlib import Path
import os
from config import DOWNLOADS_DIR
from typing import Optional
import re
import logging

logger = logging.getLogger(__name__)

os.makedirs(DOWNLOADS_DIR, exist_ok=True)


def get_yt_dlp_format(quality: str, url: str = ''):
    """Получить формат для yt-dlp на основе качества"""
    is_shorts = 'shorts' in url.lower() or 'tiktok' in url.lower() or 'instagram' in url.lower()
    is_youtube = 'youtube.com' in url.lower() or 'youtu.be' in url.lower()

    if is_youtube and is_shorts:
        formats = {
            'worst': 'worst[ext=mp4]/worst',
            '480': 'bestvideo[height<=480]+bestaudio/best[height<=480]/best',
            '720': 'bestvideo[height<=720]+bestaudio/best[height<=720]/best',
            '1080': 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best',
            'best': 'bestvideo+bestaudio/best'
        }
    elif is_shorts:
        formats = {
            'worst': 'worst',
            '480': 'best[height<=480]/best',
            '720': 'best[height<=720]/best',
            '1080': 'best[height<=1080]/best',
            'best': 'best'
        }
    else:
        # Для YouTube используем прогрессивные форматы (видео+аудио вместе)
        formats = {
            'worst': 'worst',
            '480': 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480]/best',
            '720': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]/best',
            '1080': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]/best',
            'best': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best'
        }
    return formats.get(quality, formats['best'])


def extract_video_id(url: str) -> str:
    """Извлечь ID видео из YouTube URL"""
    if '/shorts/' in url:
        return url.split('/shorts/')[-1].split('?')[0].split('&')[0]
    if 'v=' in url:
        return url.split('v=')[-1].split('&')[0].split('?')[0]
    if 'youtu.be/' in url:
        return url.split('youtu.be/')[-1].split('?')[0]
    return url


async def get_video_info_pytube(url: str) -> Optional[dict]:
    """Получить информацию о видео через pytubefix (быстро и стабильно)"""
    try:
        from pytubefix import YouTube

        video_id = extract_video_id(url)
        loop = asyncio.get_event_loop()

        def fetch_info():
            yt = YouTube(url)
            return {
                'duration': yt.length,
                'title': yt.title or 'video',
                'video_id': video_id,
                'pytube': True
            }

        info = await asyncio.wait_for(loop.run_in_executor(None, fetch_info), timeout=30)
        logger.info(f"Got video info from pytubefix: {info['title']}")
        return info
    except Exception as e:
        logger.debug(f"Pytubefix failed: {e}")
        return None


async def get_video_info_piped(url: str) -> Optional[dict]:
    """Получить информацию через Piped API"""
    video_id = extract_video_id(url)

    piped_instances = [
        'https://pipedapi.kavin.rooki',
        'https://pipedapi.adminforge.de',
        'https://pa.opfd.de',
        'https://pipedapi.darkness.services',
    ]

    for piped_base in piped_instances:
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(f'{piped_base}/videostreams/{video_id}', timeout=15) as response:
                    if response.status == 200:
                        data = await response.json()
                        duration = data.get('duration', 0)
                        title = data.get('title', 'video')
                        logger.info(f"Got video info from Piped: {title}")
                        return {'duration': duration, 'title': title, 'piped': True, 'video_id': video_id}
        except Exception as e:
            logger.debug(f"Piped {piped_base} failed: {e}")
            continue

    return None


def get_browser_cookies():
    """Получить cookies из браузера и сохранить во временный файл"""
    import tempfile
    
    try:
        import browser_cookie3
        # Пробуем разные браузеры в порядке приоритета
        for cookie_func in [browser_cookie3.safari, browser_cookie3.chrome, 
                           browser_cookie3.chromium, browser_cookie3.firefox]:
            try:
                cj = cookie_func()
                # Проверяем есть ли youtube cookies
                youtube_cookies = [c for c in cj if 'youtube' in c.domain or 'youtu.be' in c.domain]
                if youtube_cookies:
                    logger.info(f"Found {len(youtube_cookies)} YouTube cookies from {cookie_func.__name__}")
                    
                    # Создаём временный файл для cookies
                    cookie_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt')
                    cookie_path = cookie_file.name
                    
                    # Netscape format header
                    cookie_file.write("# Netscape HTTP Cookie File\n")
                    cookie_file.write("# This file is generated by yt-dlp\n")
                    
                    for cookie in youtube_cookies:
                        domain = cookie.domain.lstrip('.')
                        include_subdomains = 'TRUE' if domain.startswith('.') or len(domain.split('.')) > 2 else 'FALSE'
                        path = cookie.path if cookie.path else '/'
                        secure = 'TRUE' if cookie.secure else 'FALSE'
                        expires = str(cookie.expires) if cookie.expires else '0'
                        name = cookie.name
                        value = cookie.value
                        cookie_file.write(f"{domain}\t{include_subdomains}\t{path}\t{secure}\t{expires}\t{name}\t{value}\n")
                    cookie_file.close()
                    
                    logger.info(f"Saved cookies to {cookie_path}")
                    return cookie_path
            except Exception as e:
                logger.debug(f"Failed to get cookies from {cookie_func.__name__}: {e}")
                continue
        logger.warning("No YouTube cookies found in any browser")
        return None
    except Exception as e:
        logger.error(f"Error getting browser cookies: {e}")
        return None


async def get_video_info(url: str) -> Optional[dict]:
    """Получить информацию о видео через yt-dlp"""
    is_youtube = 'youtube.com' in url.lower() or 'youtu.be' in url.lower()

    # Получаем cookies из браузера для YouTube (опционально)
    cookie_file = None
    if is_youtube:
        cookie_file = get_browser_cookies()

    # Используем yt-dlp с правильными настройками
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'socket_timeout': 30,
        'extractor_retries': 2,
        'no_check_certificate': True,
        'skip_download': True,
        'ignoreerrors': True,
        'noplaylist': True,
        'format': 'all',
        # Обход блокировки YouTube
        'extractor_args': {
            'youtube': {
                'player_client': ['ios', 'web', 'tv'],
                'player_skip': ['webpage', 'configs']
            }
        } if is_youtube else {}
    }

    # Добавляем cookies файл если есть
    if cookie_file:
        ydl_opts['cookiefile'] = cookie_file

    try:
        loop = asyncio.get_event_loop()
        def extract():
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(url, download=False)
        info = await asyncio.wait_for(loop.run_in_executor(None, extract), timeout=60)
        if info:
            duration = info.get('duration', 0)
            title = info.get('title', 'video')
            logger.info(f"Got video info from yt-dlp: {title}, duration={duration}")
            return {'duration': duration, 'title': title}
        return None
    except asyncio.TimeoutError:
        logger.error("Timeout getting video info (60s)")
        return None
    except Exception as e:
        logger.error(f"Error getting video info: {e}", exc_info=True)
        return None


async def download_video_pytube(url: str, quality: str, filepath: Path) -> Optional[str]:
    """Скачать видео через pytubefix"""
    try:
        import ssl
        from pytubefix import YouTube

        # Отключаем проверку SSL сертификатов
        ssl._create_default_https_context = ssl._create_unverified_context

        loop = asyncio.get_event_loop()

        def download():
            logger.info(f"Pytubefix: starting download, url={url}, quality={quality}")
            yt = YouTube(url)
            logger.info(f"Pytubefix: video loaded, title={yt.title}")

            # Выбираем поток с нужным качеством
            target_height = {'worst': 144, '480': 480, '720': 720, '1080': 1080, 'best': 9999}.get(quality, 720)
            logger.info(f"Pytubefix: target_height={target_height}")

            selected = None
            audio_stream = None
            
            # Для 1080p и best сначала пробуем адаптивные потоки (там максимальное качество)
            if quality in ['1080', 'best']:
                streams = yt.streams.filter(progressive=False, type='video')
                logger.info(f"Pytubefix: found {len(streams)} adaptive streams (high quality)")
                for stream in streams:
                    if stream.resolution:
                        height = int(stream.resolution.replace('p', ''))
                        if height <= target_height:
                            if selected is None or height > int(selected.resolution.replace('p', '')):
                                selected = stream
                                logger.info(f"Pytubefix: selected adaptive stream {selected.resolution}")
                
                # Если адаптивных нет, пробуем прогрессивные
                if not selected:
                    streams = yt.streams.filter(progressive=True, type='video')
                    logger.info(f"Pytubefix: found {len(streams)} progressive streams (fallback)")
                    for stream in streams:
                        if stream.resolution:
                            height = int(stream.resolution.replace('p', ''))
                            if height <= target_height:
                                if selected is None or height > int(selected.resolution.replace('p', '')):
                                    selected = stream
                                    logger.info(f"Pytubefix: selected progressive stream {selected.resolution}")
                else:
                    # Для адаптивных потоков также скачиваем аудио
                    audio_streams = yt.streams.filter(progressive=False, type='audio')
                    audio_stream = audio_streams.order_by('abr').desc().first()
                    if audio_stream:
                        logger.info(f"Pytubefix: selected audio stream {audio_stream.abr}")
            
            # Для 720p и ниже используем прогрессивные (видео+аудио вместе)
            else:
                streams = yt.streams.filter(progressive=True, type='video')
                logger.info(f"Pytubefix: found {len(streams)} progressive streams")
                for stream in streams:
                    if stream.resolution:
                        height = int(stream.resolution.replace('p', ''))
                        if height <= target_height:
                            if selected is None or height > int(selected.resolution.replace('p', '')):
                                selected = stream
                                logger.info(f"Pytubefix: selected progressive stream {selected.resolution}")

            if not selected:
                # Если ничего не подошло, берем первый доступный
                selected = yt.streams.first()
                logger.info(f"Pytubefix: fallback to first stream {selected.resolution if selected else 'None'}")

            if not selected:
                logger.error("Pytubefix: no streams available")
                return None

            # Скачиваем видео
            logger.info(f"Pytubefix: downloading video to {filepath}")
            video_path = selected.download(output_path=str(filepath.parent), filename=filepath.name)
            
            # Если есть отдельный аудио поток, скачиваем и объединяем
            if audio_stream:
                import subprocess
                audio_path = str(filepath.parent) + '/audio_' + filepath.name
                logger.info(f"Pytubefix: downloading audio to {audio_path}")
                audio_stream.download(output_path=str(filepath.parent), filename='audio_' + filepath.name)
                
                # Объединяем видео и аудио через ffmpeg
                logger.info(f"Pytubefix: merging video and audio")
                temp_path = str(filepath.parent) + '/merged_' + filepath.name
                subprocess.run([
                    'ffmpeg', '-i', video_path, '-i', audio_path,
                    '-c:v', 'copy', '-c:a', 'aac', '-strict', 'experimental',
                    temp_path, '-y'
                ], check=True, capture_output=True)
                
                # Удаляем временные файлы
                os.remove(video_path)
                os.remove(audio_path)
                os.rename(temp_path, str(filepath))
                logger.info(f"Pytubefix: merged file saved to {filepath}")
            else:
                logger.info(f"Pytubefix: download complete")
            
            return str(filepath)

        result = await asyncio.wait_for(loop.run_in_executor(None, download), timeout=300)
        logger.info(f"Downloaded via pytubefix: {filepath}")
        return result
    except Exception as e:
        logger.error(f"Pytubefix download failed: {e}", exc_info=True)
        return None


async def download_video_piped(url: str, quality: str, filepath: Path, video_id: str) -> Optional[str]:
    """Скачать видео через Piped API"""
    piped_instances = [
        'https://pipedapi.kavin.rooki',
        'https://pipedapi.adminforge.de',
        'https://pa.opfd.de',
        'https://pipedapi.darkness.services',
    ]

    try:
        import aiohttp
        
        for piped_base in piped_instances:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(f'{piped_base}/videostreams/{video_id}', timeout=30) as response:
                        if response.status != 200:
                            continue

                        data = await response.json()
                        streams = data.get('videoStreams', [])

                        if not streams:
                            continue

                        # Выбираем лучший поток
                        target_height = {'worst': 144, '480': 480, '720': 720, '1080': 1080, 'best': 9999}.get(quality, 720)
                        selected_stream = None
                        
                        for stream in streams:
                            height = stream.get('height', 0)
                            if height <= target_height:
                                if selected_stream is None or height > selected_stream.get('height', 0):
                                    selected_stream = stream

                        if not selected_stream:
                            selected_stream = streams[-1]

                        video_url = selected_stream.get('url')
                        logger.info(f"Downloading from Piped: {selected_stream.get('quality')}")

                        async with session.get(video_url, timeout=300) as video_response:
                            if video_response.status == 200:
                                with open(filepath, 'wb') as f:
                                    f.write(await video_response.read())
                                logger.info(f"Downloaded from Piped: {filepath}")
                                return str(filepath)
            except Exception as e:
                logger.debug(f"Piped {piped_base} download failed: {e}")
                continue

        logger.error("All Piped instances failed for download")
        return None
    except Exception as e:
        logger.error(f"Piped download error: {e}")
        return None


async def download_video(url: str, quality: str, is_short: bool, user_id: int, video_info: dict = None) -> Optional[str]:
    """Скачать видео через pytubefix (YouTube) или yt-dlp (другие сервисы)"""
    is_youtube = 'youtube.com' in url.lower() or 'youtu.be' in url.lower()
    
    # Для YouTube используем pytubefix
    if is_youtube:
        logger.info(f"Using pytubefix for YouTube: {url}")
        info = video_info or await get_video_info(url)
        if not info:
            logger.error("No video info available")
            return None
        
        title = re.sub(r'[^\w\s-]', '', info['title'].replace(' ', '_'))[:50]
        filepath = Path(DOWNLOADS_DIR) / f"{user_id}_{int(asyncio.get_event_loop().time())}_{title}.mp4"
        
        # Скачиваем через pytubefix
        result = await download_video_pytube(url, quality, filepath)
        
        if result and os.path.exists(filepath):
            logger.info(f"Downloaded via pytubefix: {filepath}, size={os.path.getsize(filepath)}")
            return str(filepath)
        else:
            logger.warning(f"Pytubefix download failed, trying yt-dlp fallback")
            # Fallback на yt-dlp если pytubefix не сработал
            return await download_video_ytdlp(url, quality, is_short, user_id, video_info)
    
    # Для остальных сервисов используем yt-dlp
    return await download_video_ytdlp(url, quality, is_short, user_id, video_info)


async def download_video_ytdlp(url: str, quality: str, is_short: bool, user_id: int, video_info: dict = None) -> Optional[str]:
    """Скачать видео через yt-dlp (для не-Youtube сервисов)"""
    info = video_info or await get_video_info(url)

    if not info:
        logger.error("No video info available")
        return None

    title = re.sub(r'[^\w\s-]', '', info['title'].replace(' ', '_'))[:50]
    filepath = Path(DOWNLOADS_DIR) / f"{user_id}_{int(asyncio.get_event_loop().time())}_{title}.mp4"
    video_format = get_yt_dlp_format(quality, url)

    is_youtube = 'youtube.com' in url.lower() or 'youtu.be' in url.lower()
    is_tiktok = 'tiktok.com' in url.lower()
    is_instagram = 'instagram.com' in url.lower()

    # Получаем cookies из браузера для YouTube
    cookie_file = None
    if is_youtube:
        cookie_file = get_browser_cookies()

    ydl_opts = {
        'format': video_format,
        'outtmpl': str(filepath),
        'quiet': True,
        'no_warnings': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'socket_timeout': 90,
        'extractor_retries': 2,
        'noplaylist': True,
        'hls_prefer_native': True,
        'fragment_retries': 3,
        'retry_sleep': 1,
        'concurrent_fragment_downloads': 2,
        'ignoreerrors': True,
        'skip_unavailable_fragments': True,
        'merge_output_format': 'mp4',
        'no_check_certificate': True,
        # FFmpeg options for merging
        'merge_output_format': 'mp4',
        'postprocessors': [{
            'key': 'FFmpegVideoConvertor',
            'preferedformat': 'mp4',
        }],
    }

    # Для YouTube используем TV клиент + cookies (опционально)
    if is_youtube:
        ydl_opts.update({
            'extractor_args': {
                'youtube': {
                    'player_client': ['tv', 'ios', 'web'],
                    'player_skip': ['webpage', 'configs']
                }
            },
        })
        # Добавляем cookies файл если есть
        if cookie_file:
            ydl_opts['cookiefile'] = cookie_file

    if is_tiktok:
        ydl_opts.update({
            'extractor_args': {
                'tiktok': {'player_client': ['web']}
            }
        })
    elif is_instagram:
        ydl_opts.update({
            'extractor_args': {
                'instagram': {'extract_private': True}
            }
        })

    try:
        loop = asyncio.get_event_loop()
        def download():
            logger.info(f"yt-dlp: starting download, url={url}, format={video_format}")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                result = ydl.download([url])
                logger.info(f"yt-dlp: download result={result}")
                return result
        logger.info(f"yt-dlp: timeout=600s")
        await asyncio.wait_for(loop.run_in_executor(None, download), timeout=600)

        if filepath.exists() and filepath.stat().st_size > 0:
            logger.info(f"Downloaded: {filepath}, size={filepath.stat().st_size}")
            return str(filepath)
        else:
            logger.warning(f"File not found or empty: {filepath}")
    except asyncio.TimeoutError:
        logger.error("Download timeout (600s)")
    except Exception as e:
        logger.error(f"Download error: {e}", exc_info=True)

    return None
