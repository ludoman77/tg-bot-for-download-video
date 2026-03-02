import asyncio
import os
from pathlib import Path
from config import DOWNLOADS_DIR, VIDEO_DELETE_DELAY

async def delete_after(path: str, delay: int = VIDEO_DELETE_DELAY):
    await asyncio.sleep(delay)
    try:
        os.remove(path)
        print(f"Deleted {path}")
    except Exception:
        pass