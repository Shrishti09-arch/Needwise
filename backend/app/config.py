import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "needwise.db"

class Settings:
    PROJECT_NAME: str = "NeedWise API"
    PROJECT_VERSION: str = "2.0.0"
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")
    DEFAULT_CURRENCY_SYMBOL: str = "₹"
    FRONTEND_DIR: Path = BASE_DIR.parent / "frontend"

settings = Settings()
