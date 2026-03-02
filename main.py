# -*- coding: utf-8 -*-
import asyncio
import logging
import os
import sys
import signal
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from handlers import start_router, short_router, long_router, instruction_router, support_router, admin_router
from handlers.short_video import set_bot as set_short_bot
from handlers.long_video import set_bot as set_long_bot
from utils.cleanup import periodic_cleanup
from database.db import init_db

# PID-файл для защиты от множественных запусков
PID_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bot.pid')


def check_single_instance():
    """Проверка на единственный экземпляр бота"""
    if os.path.exists(PID_FILE):
        with open(PID_FILE, 'r') as f:
            old_pid = int(f.read().strip())
        # Проверяем, запущен ли старый процесс
        try:
            os.kill(old_pid, 0)  # Сигнал 0 проверяет существование процесса
            logging.error(f"Бот уже запущен с PID={old_pid}. Завершаю этот экземпляр.")
            sys.exit(1)
        except ProcessLookupError:
            # Старый процесс не найден, удаляем PID-файл
            logging.warning(f"Найден stale PID-файл (процесс {old_pid} не найден). Удаляю.")
            os.remove(PID_FILE)

    # Записываем текущий PID
    with open(PID_FILE, 'w') as f:
        f.write(str(os.getpid()))
    logging.info(f"PID={os.getpid()} записан в {PID_FILE}")


def cleanup_pid_file(signum=None, frame=None):
    """Удаление PID-файла при завершении"""
    if os.path.exists(PID_FILE):
        with open(PID_FILE, 'r') as f:
            pid = int(f.read().strip())
        if pid == os.getpid():
            os.remove(PID_FILE)
            logging.info(f"PID-файл {PID_FILE} удален")
    sys.exit(0)


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('bot.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

    # Проверка на единственный экземпляр
    check_single_instance()

    # Обработка сигналов для корректного завершения
    signal.signal(signal.SIGINT, cleanup_pid_file)
    signal.signal(signal.SIGTERM, cleanup_pid_file)

    # Создаём сессию с увеличенным таймаутом для отправки больших файлов
    from aiogram.client.session.aiohttp import AiohttpSession
    session = AiohttpSession(
        timeout=300  # 5 минут на отправку больших видео
    )
    bot = Bot(token=BOT_TOKEN, session=session)
    
    # Устанавливаем глобальную ссылку на бота для хендлеров
    set_short_bot(bot)
    set_long_bot(bot)
    
    dp = Dispatcher()

    dp.include_routers(
        start_router, short_router, long_router,
        instruction_router, support_router, admin_router
    )

    await init_db()

    # Запуск планировщика очистки (каждые 1 час)
    asyncio.create_task(periodic_cleanup(1))

    # Удаление вебхука перед запуском polling (чтобы избежать конфликтов)
    await bot.delete_webhook()

    logging.info("Starting bot polling...")
    try:
        await dp.start_polling(bot)
    finally:
        cleanup_pid_file()

if __name__ == '__main__':
    asyncio.run(main())
