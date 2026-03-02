import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID', 0))

DB_PATH = 'database/bot.db'
DOWNLOADS_DIR = 'downloads'
MAX_REQUESTS = 5
REQUEST_WINDOW = 12 * 3600  # 12 hours
SHORT_VIDEO_MAX_DURATION = 150  # seconds
LONG_VIDEO_MAX_DURATION = 3600  # 60 minutes
VIDEO_DELETE_DELAY = 300  # 5 minutes