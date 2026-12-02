"""Settings loaded from the .env file in the project root."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]  # project root (above api/)
load_dotenv(ROOT / ".env")


def _path(value: str) -> Path:
    """Resolve a relative path against the project root."""
    p = Path(value)
    return p if p.is_absolute() else (ROOT / p).resolve()


def _db_path(url: str) -> Path:
    # Only sqlite is supported in V1: sqlite:///./app.db
    if not url.startswith("sqlite:///"):
        raise ValueError("DATABASE_URL must start with sqlite:///")
    return _path(url[len("sqlite:///"):])


APP_SECRET = os.getenv("APP_SECRET", "")
DB_PATH = _db_path(os.getenv("DATABASE_URL", "sqlite:///./app.db"))
STORAGE_DIR = _path(os.getenv("STORAGE_DIR", "./storage"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "100"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()]
# 3D build (Phase 8)
BLENDER_PATH = os.getenv("BLENDER_PATH", "").strip()
BUILD_TIMEOUT_S = int(os.getenv("BUILD_TIMEOUT_S", "300"))


def builder_ready() -> bool:
    """True when the 3D build program is set and found."""
    return bool(BLENDER_PATH) and Path(BLENDER_PATH).is_file()


def problems() -> list[str]:
    """Return config problems so the health check can report them."""
    out = []
    if not APP_SECRET or APP_SECRET == "change-me":
        out.append("APP_SECRET is not set")
    if not ADMIN_EMAIL or not ADMIN_PASSWORD or ADMIN_PASSWORD == "change-me":
        out.append("ADMIN_EMAIL / ADMIN_PASSWORD are not set")
    if not builder_ready():
        out.append("BLENDER_PATH is not set or not found (automatic 3D build is off)")
    return out
