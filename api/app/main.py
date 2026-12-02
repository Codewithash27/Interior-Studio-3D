"""Interior 3D Studio API."""
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .builder import build_queue
from .db import init_db
from .routes import admin, auth, jobs, projects, templates


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Refuse to run with a missing or default secret: tokens would be forgeable.
    if len(config.APP_SECRET) < 16 or config.APP_SECRET == "change-me":
        raise RuntimeError("Set APP_SECRET in .env (at least 16 characters).")
    config.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    init_db()
    build_queue.resume_unfinished()  # builds that were waiting when the server stopped
    yield


app = FastAPI(title="Interior 3D Studio API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(jobs.router)
app.include_router(admin.router)
app.include_router(templates.router)


@app.get("/health")
def health() -> dict:
    """Simple check: database opens, storage is writable, config is filled in."""
    try:
        with sqlite3.connect(config.DB_PATH) as db:
            db.execute("select 1")
        db_ok = True
    except sqlite3.Error:
        db_ok = False
    storage_ok = config.STORAGE_DIR.is_dir()
    return {
        "status": "ok" if db_ok and storage_ok else "error",
        "database": db_ok,
        "storage": storage_ok,
        "builder": config.builder_ready(),
        "config_warnings": config.problems(),
    }
