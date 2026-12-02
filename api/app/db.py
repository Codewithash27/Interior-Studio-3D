"""SQLite database: schema, connections and admin seeding."""
import sqlite3
from datetime import datetime, timezone

from . import config

SCHEMA = """
create table if not exists users (
    id integer primary key,
    email text not null unique collate nocase,
    password_hash text not null,
    role text not null check (role in ('user', 'admin'))
);
create table if not exists projects (
    id integer primary key,
    user_id integer not null references users(id),
    name text not null,
    created text not null
);
create table if not exists jobs (
    id integer primary key,
    project_id integer not null references projects(id),
    status text not null check (status in ('draft', 'received', 'building', 'review', 'ready', 'failed')),
    created text not null,
    started text,
    finished text,
    approved_by integer references users(id)
);
create table if not exists files (
    id integer primary key,
    job_id integer not null references jobs(id),
    kind text not null check (kind in ('input', 'output')),
    type text not null,
    name text not null,
    path text not null,
    size integer not null,
    created text not null
);
create index if not exists idx_projects_user on projects(user_id);
create index if not exists idx_jobs_project on jobs(project_id);
create index if not exists idx_files_job on files(job_id);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    # one connection per request, but FastAPI may hand it between threads
    con = sqlite3.connect(config.DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("pragma foreign_keys = on")
    return con


def get_db():
    """FastAPI dependency: one connection per request, committed at the end."""
    con = connect()
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db() -> None:
    with connect() as con:
        con.executescript(SCHEMA)
        add_missing_columns(con)
        seed_admin(con)


# columns added after the first version (Phase 8); added to older databases on start
NEW_JOB_COLUMNS = {"error": "text", "notes": "text"}


def add_missing_columns(con: sqlite3.Connection) -> None:
    have = {row[1] for row in con.execute("pragma table_info(jobs)")}
    for name, kind in NEW_JOB_COLUMNS.items():
        if name not in have:
            con.execute(f"alter table jobs add column {name} {kind}")


def seed_admin(con: sqlite3.Connection) -> None:
    """Create (or update the password of) the admin from .env."""
    from .security import hash_password, verify_password

    email, password = config.ADMIN_EMAIL, config.ADMIN_PASSWORD
    if not email or not password:
        return
    row = con.execute("select id, password_hash from users where email = ?", (email,)).fetchone()
    if row is None:
        con.execute(
            "insert into users (email, password_hash, role) values (?, ?, 'admin')",
            (email, hash_password(password)),
        )
    elif not verify_password(password, row["password_hash"]):
        con.execute(
            "update users set password_hash = ?, role = 'admin' where id = ?",
            (hash_password(password), row["id"]),
        )
