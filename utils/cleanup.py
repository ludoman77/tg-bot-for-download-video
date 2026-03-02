import os
import time
import asyncio
import logging
import shutil
from config import DOWNLOADS_DIR

logger = logging.getLogger(__name__)


def cleanup_old_files(max_age_hours: int = 24):
    """Удалить файлы старше указанного времени (в часах)"""
    if not os.path.exists(DOWNLOADS_DIR):
        return

    now = time.time()
    max_age_seconds = max_age_hours * 3600
    deleted_count = 0
    deleted_size = 0

    for filename in os.listdir(DOWNLOADS_DIR):
        filepath = os.path.join(DOWNLOADS_DIR, filename)
        
        # Пропускаем директории
        if os.path.isdir(filepath):
            continue
        
        # Пропускаем .gitkeep и другие системные файлы
        if filename.startswith('.'):
            continue

        try:
            file_mtime = os.path.getmtime(filepath)
            file_age = now - file_mtime

            if file_age > max_age_seconds:
                file_size = os.path.getsize(filepath)
                os.remove(filepath)
                deleted_count += 1
                deleted_size += file_size
                logger.info(f"Удален старый файл: {filename} ({file_size / 1024 / 1024:.2f} MB)")
        except Exception as e:
            logger.error(f"Ошибка при удалении файла {filename}: {e}")

    if deleted_count > 0:
        logger.info(f"Очистка завершена: удалено {deleted_count} файлов ({deleted_size / 1024 / 1024:.2f} MB)")


async def periodic_cleanup(interval_hours: int = 24):
    """Периодическая очистка каждые interval_hours часов"""
    logger.info(f"Запуск планировщика очистки: каждые {interval_hours} часов")
    
    while True:
        await asyncio.sleep(interval_hours * 3600)
        logger.info("Запуск плановой очистки папки downloads...")
        cleanup_old_files(interval_hours)


def delete_downloads_folder():
    """Полное удаление папки downloads и её содержимого"""
    if not os.path.exists(DOWNLOADS_DIR):
        print(f"❌ Папка {DOWNLOADS_DIR} не существует")
        return False
    
    try:
        # Удаляем всё содержимое папки, но не саму папку
        for filename in os.listdir(DOWNLOADS_DIR):
            filepath = os.path.join(DOWNLOADS_DIR, filename)
            
            if os.path.isfile(filepath) or os.path.islink(filepath):
                os.unlink(filepath)
            elif os.path.isdir(filepath):
                shutil.rmtree(filepath)
        
        print(f"✅ Папка {DOWNLOADS_DIR} успешно очищена")
        logger.info(f"Папка {DOWNLOADS_DIR} очищена вручную")
        return True
    except Exception as e:
        print(f"❌ Ошибка при очистке: {e}")
        logger.error(f"Ошибка при очистке {DOWNLOADS_DIR}: {e}")
        return False


if __name__ == "__main__":
    """Запуск из командной строки"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "delete":
        delete_downloads_folder()
    else:
        print("Использование:")
        print("  python -m utils.cleanup delete  - очистить папку downloads")
