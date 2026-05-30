from pathlib import Path
from zoneinfo import ZoneInfo

APP_TIMEZONE = ZoneInfo("Asia/Shanghai")
BACKEND_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_ROOT / "data"
DATABASE_PATH = DATA_DIR / "assistant.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"
