import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "")
TEAM_CODE = os.getenv("TEAM_CODE", "")
DB_PATH = os.getenv("DB_PATH", "holly.db")
TZ_NAME = os.getenv("TZ_NAME", "Asia/Bishkek")
DEFAULT_REMIND = os.getenv("DEFAULT_REMIND", "09:00")
RUN_BOT = os.getenv("RUN_BOT", "1") == "1"
