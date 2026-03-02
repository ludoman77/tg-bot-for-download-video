import aiosqlite
import asyncio
from typing import Optional, Dict, Any
from config import DB_PATH

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                lang TEXT DEFAULT 'ru',
                requests_count INTEGER DEFAULT 0,
                last_reset INTEGER DEFAULT 0,
                is_admin INTEGER DEFAULT 0,
                is_blocked INTEGER DEFAULT 0
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS user_usernames (
                user_id INTEGER,
                username TEXT,
                updated_at INTEGER,
                PRIMARY KEY (user_id)
            )
        ''')
        # Добавляем колонку is_admin если её нет
        try:
            await db.execute('ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0')
        except aiosqlite.OperationalError:
            pass  # Колонка уже существует
        # Добавляем колонку is_blocked если её нет
        try:
            await db.execute('ALTER TABLE users ADD COLUMN is_blocked INTEGER DEFAULT 0')
        except aiosqlite.OperationalError:
            pass  # Колонка уже существует
        await db.commit()

async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return {
                    'user_id': row[0],
                    'lang': row[1],
                    'requests_count': row[2],
                    'last_reset': row[3],
                    'is_admin': row[4] if len(row) > 4 else 0,
                    'is_blocked': row[5] if len(row) > 5 else 0
                }
    return None

async def set_user_lang(user_id: int, lang: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR REPLACE INTO users (user_id, lang, requests_count, last_reset) VALUES (?, ?, 0, 0)',
            (user_id, lang)
        )
        await db.commit()

async def update_user_username(user_id: int, username: str):
    """Сохранить username пользователя"""
    if not username:
        return
    import time
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR REPLACE INTO user_usernames (user_id, username, updated_at) VALUES (?, ?, ?)',
            (user_id, username.lower(), int(time.time()))
        )
        await db.commit()

async def can_make_request(user_id: int) -> tuple[bool, bool]:
    """Проверить, может ли пользователь сделать запрос. Возвращает (can_make_request, is_blocked)"""
    import logging
    from config import ADMIN_ID
    logger = logging.getLogger(__name__)

    # Для админа лимитов нет
    if user_id == ADMIN_ID:
        return True, False

    user = await get_user(user_id)
    if not user:
        return True, False

    # Проверяем, заблокирован ли пользователь
    if user.get('is_blocked', 0):
        return False, True

    import time
    now = int(time.time())
    logger.info(f"can_make_request: user_id={user_id}, requests_count={user['requests_count']}, last_reset={user['last_reset']}, now={now}, diff={now - user['last_reset']}")

    if now - user['last_reset'] > 43200:  # 12 hours
        await reset_requests(user_id)
        logger.info(f"can_make_request: reset_requests called, returning True")
        return True, False
    # Проверяем, есть ли у пользователя доступные запросы (requests_count < 5)
    result = user['requests_count'] < 5
    logger.info(f"can_make_request: requests_count={user['requests_count']}, result={result}")
    return result, False

async def add_request(user_id: int):
    import logging
    logger = logging.getLogger(__name__)
    
    # Сначала получим текущее значение
    user = await get_user(user_id)
    current_count = user['requests_count'] if user else 0
    logger.info(f"add_request: user_id={user_id}, current_count={current_count}, new_count={current_count + 1}")
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE users SET requests_count = requests_count + 1 WHERE user_id = ?', (user_id,))
        await db.commit()
    
    # Проверим, что записалось
    user_after = await get_user(user_id)
    logger.info(f"add_request: after update, requests_count={user_after['requests_count'] if user_after else 'None'}")

async def reset_requests(user_id: int):
    import time
    now = int(time.time())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET requests_count = 0, last_reset = ? WHERE user_id = ?',
            (now, user_id)
        )
        await db.commit()

async def get_stats() -> Dict[str, int]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('SELECT COUNT(*) FROM users') as cursor:
            total_users = await cursor.fetchone()
        async with db.execute('SELECT SUM(requests_count) FROM users WHERE requests_count > 0') as cursor:
            active_requests = await cursor.fetchone()
            return {'users': total_users[0], 'total_requests': active_requests[0] or 0}

async def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    """Получить пользователя по username (без @) или user_id"""
    if not username:
        return None
    
    # Проверяем, не является ли ввод user_id (число)
    try:
        user_id = int(username.lstrip('@'))
        return await get_user(user_id)
    except ValueError:
        pass
    
    # Ищем по username
    username_clean = username.lower().lstrip('@')
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            'SELECT u.* FROM users u JOIN user_usernames uu ON u.user_id = uu.user_id WHERE uu.username = ?',
            (username_clean,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return {
                    'user_id': row[0],
                    'lang': row[1],
                    'requests_count': row[2],
                    'last_reset': row[3]
                }
    return None

async def reset_user_requests(user_id: int) -> bool:
    """Сбросить лимиты пользователя"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET requests_count = 0, last_reset = ? WHERE user_id = ?',
            (0, user_id)
        )
        await db.commit()
        return True

async def get_all_users() -> list:
    """Получить всех пользователей с username"""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('''
            SELECT u.user_id, u.lang, u.requests_count, u.last_reset, uu.username, u.is_blocked 
            FROM users u 
            LEFT JOIN user_usernames uu ON u.user_id = uu.user_id
        ''') as cursor:
            rows = await cursor.fetchall()
            return [{'user_id': r[0], 'lang': r[1], 'requests_count': r[2], 'last_reset': r[3], 'username': r[4], 'is_blocked': r[5]} for r in rows]

async def get_username(user_id: int) -> Optional[str]:
    """Получить username по user_id"""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('SELECT username FROM user_usernames WHERE user_id = ?', (user_id,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None


async def get_active_users() -> list:
    """Получить активных пользователей (сделавших запросы за последние 24 часа) с username"""
    import time
    now = int(time.time())
    day_seconds = 24 * 3600
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('''
            SELECT u.user_id, u.lang, u.requests_count, u.last_reset, uu.username, u.is_blocked 
            FROM users u 
            LEFT JOIN user_usernames uu ON u.user_id = uu.user_id
            WHERE u.requests_count > 0 AND (u.last_reset = 0 OR ? - u.last_reset < ?)
        ''', (now, day_seconds)) as cursor:
            rows = await cursor.fetchall()
            return [{'user_id': r[0], 'lang': r[1], 'requests_count': r[2], 'last_reset': r[3], 'username': r[4], 'is_blocked': r[5]} for r in rows]


async def reset_user_ban(user_id: int) -> bool:
    """Снять ограничение с пользователя (сбросить лимиты и разблокировать)"""
    import time
    now = int(time.time())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET requests_count = 0, last_reset = ?, is_blocked = 0 WHERE user_id = ?',
            (now, user_id)
        )
        await db.commit()
        return True


async def set_admin_status(user_id: int, is_admin: bool = True) -> bool:
    """Установить статус администратора для пользователя"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET is_admin = ? WHERE user_id = ?',
            (1 if is_admin else 0, user_id)
        )
        await db.commit()
        return True


async def ban_user(user_id: int) -> bool:
    """Заблокировать пользователя (добавить в черный список)"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET is_blocked = 1 WHERE user_id = ?',
            (user_id,)
        )
        await db.commit()
        return True


async def unban_user(user_id: int) -> bool:
    """Разблокировать пользователя (убрать из черного списка)"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET is_blocked = 0 WHERE user_id = ?',
            (user_id,)
        )
        await db.commit()
        return True


async def is_user_blocked(user_id: int) -> bool:
    """Проверить, заблокирован ли пользователь"""
    user = await get_user(user_id)
    if not user:
        return False
    return bool(user.get('is_blocked', 0))
