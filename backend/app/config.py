"""
AEROFILE Backend — Configuration
Creator: Aerone Carl P. Peñol
"""
from pydantic_settings import BaseSettings
from pathlib import Path
import os

class Settings(BaseSettings):
    APP_NAME: str = "AEROFILE"
    APP_VERSION: str = "1.0.0"
    APP_CREATOR: str = "Aerone Carl P. Peñol"
    DEBUG: bool = False

    # Directories
    BASE_DIR: Path = Path(__file__).parent.parent
    TEMP_DIR: Path = BASE_DIR / "temp"

    # Upload limits (2 GB max per file, 4 GB per session)
    MAX_FILE_SIZE: int = 2 * 1024 * 1024 * 1024       # 2 GB per file
    MAX_SESSION_SIZE: int = 4 * 1024 * 1024 * 1024    # 4 GB total per session
    MAX_FILES_PER_SESSION: int = 50

    # Session lifetime in seconds
    SESSION_TTL: int = 3600  # 1 hour

    # CORS
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
    ]

    # PDF preview
    PREVIEW_DPI: int = 150
    PREVIEW_MAX_WIDTH: int = 800

    # LibreOffice (optional)
    LIBREOFFICE_PATH: str = os.environ.get(
        "LIBREOFFICE_PATH", "soffice"
    )

    class Config:
        env_file = ".env"

settings = Settings()

# Ensure temp directory exists
settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
