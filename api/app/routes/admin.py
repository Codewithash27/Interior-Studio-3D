"""Admin routes: all jobs, outputs, status, approve, inputs zip, users."""
import os
import sqlite3
import tempfile
import zipfile

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.background import BackgroundTask

from .. import config, storage
from ..builder import build_queue
from ..db import get_db, now
from ..jobs import file_view, get_job, job_view
from ..security import hash_password, require_admin

router = APIRouter(prefix="/admin", tags=["admin"])

# statuses the admin can set by hand ("ready" only through approve)
MANUAL_STATUSES = {"received", "building", "review", "failed"}


@router.get("/jobs")
def list_jobs(status: str | None = None, db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)) -> list[dict]:
    sql = """select j.id, j.status, j.created, j.started, j.finished, p.name as project_name, u.email,
                    (select count(*) from files f where f.job_id = j.id and f.kind = 'input') as inputs,
                    (select count(*) from files f where f.job_id = j.id and f.kind = 'output') as outputs
             from jobs j join projects p on p.id = j.project_id join users u on u.id = p.user_id"""
    args: tuple = ()
    if status:
        sql += " where j.status = ?"
        args = (status,)
    else:
        sql += " where j.status != 'draft'"  # drafts are still being filled in by the user
    rows = db.execute(sql + " order by j.id desc", args).fetchall()
    return [dict(r) for r in rows]


@router.get("/jobs/{job_id}")
def read_job(job_id: int, db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)) -> dict:
    job = get_job(db, job_id, admin)
    data = job_view(db, job, admin)
    data["user_email"] = db.execute("select email from users where id = ?", (job["user_id"],)).fetchone()[0]
    data["error"] = job["error"]
    data["build_log"] = _build_log(job_id)
    data["builder_ready"] = config.builder_ready()
    return data


def _build_log(job_id: int, lines: int = 80) -> list[str]:
    """Our own progress lines from the last build (other program output is left out)."""
    path = storage.job_dir(job_id, "build") / "build.log"
    if not path.is_file():
        return []
    keep = [ln.rstrip() for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
            if ln.startswith("[")]
    return keep[-lines:]


@router.post("/jobs/{job_id}/rebuild")
def rebuild(job_id: int, db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)) -> dict:
    """Run the automatic 3D build again (e.g. after a failed build)."""
    job = get_job(db, job_id, admin)
    if job["status"] == "draft":
        raise HTTPException(409, "This job has not been started yet.")
    if not config.builder_ready():
        raise HTTPException(409, "The automatic 3D build is not set up on the server.")
    db.execute("update jobs set status = 'received', error = null, approved_by = null where id = ?", (job_id,))
    db.commit()
    build_queue.enqueue(job_id)
    return job_view(db, get_job(db, job_id, admin), admin)


@router.post("/jobs/{job_id}/outputs")
async def upload_outputs(
    job_id: int,
    files: list[UploadFile],
    db: sqlite3.Connection = Depends(get_db),
    admin=Depends(require_admin),
) -> list[dict]:
    job = get_job(db, job_id, admin)
    if job["status"] == "draft":
        raise HTTPException(409, "This job has not been started yet.")
    types = [storage.file_type(f, storage.OUTPUT_TYPES) for f in files]
    out_dir = storage.job_dir(job_id, "output")
    saved = []
    for upload, (ext, ftype) in zip(files, types):
        if ftype == "render":
            dest = out_dir / "renders" / storage.safe_name(upload.filename)
        else:
            dest = out_dir / storage.OUTPUT_NAMES[ftype]
        size = await storage.save(upload, dest, ext)  # replaces a file with the same name
        rel = storage.rel_path(dest)
        db.execute("delete from files where job_id = ? and kind = 'output' and path = ?", (job_id, rel))
        file_id = db.execute(
            "insert into files (job_id, kind, type, name, path, size, created) values (?, 'output', ?, ?, ?, ?, ?)",
            (job_id, ftype, dest.name, rel, size, now()),
        ).lastrowid
        saved.append(file_view(db.execute("select * from files where id = ?", (file_id,)).fetchone()))
    return saved


class StatusIn(BaseModel):
    status: str


@router.post("/jobs/{job_id}/status")
def set_status(job_id: int, body: StatusIn, db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)) -> dict:
    job = get_job(db, job_id, admin)
    if body.status not in MANUAL_STATUSES:
        raise HTTPException(400, f"Status must be one of: {', '.join(sorted(MANUAL_STATUSES))}. Use Approve for ready.")
    if job["status"] == "draft":
        raise HTTPException(409, "This job has not been started yet.")
    finished = now() if body.status == "failed" else None
    # moving away from ready takes the result away from the user again
    db.execute(
        "update jobs set status = ?, finished = ?, approved_by = null where id = ?",
        (body.status, finished, job_id),
    )
    return job_view(db, get_job(db, job_id, admin), admin)


@router.post("/jobs/{job_id}/approve")  # "Mark as ready" after a manual upload
def approve(job_id: int, db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)) -> dict:
    job = get_job(db, job_id, admin)
    if job["status"] in ("draft", "ready"):
        raise HTTPException(409, "Only started jobs that are not ready yet can be marked as ready.")
    has_output = db.execute("select 1 from files where job_id = ? and kind = 'output'", (job_id,)).fetchone()
    if not has_output:
        raise HTTPException(400, "Upload the result files before marking the job as ready.")
    db.execute(
        "update jobs set status = 'ready', finished = ?, approved_by = ? where id = ?",
        (now(), admin["id"], job_id),
    )
    return job_view(db, get_job(db, job_id, admin), admin)


@router.get("/jobs/{job_id}/inputs.zip")
def inputs_zip(job_id: int, db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)):
    get_job(db, job_id, admin)
    rows = db.execute("select * from files where job_id = ? and kind = 'input' order by id", (job_id,)).fetchall()
    if not rows:
        raise HTTPException(404, "This job has no input files.")
    fd, tmp = tempfile.mkstemp(suffix=".zip")
    os.close(fd)
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for r in rows:
            path = storage.abs_path(r["path"])
            if path.is_file():
                zf.write(path, arcname=r["name"])
    return FileResponse(
        tmp,
        filename=f"job_{job_id}_inputs.zip",
        media_type="application/zip",
        background=BackgroundTask(os.remove, tmp),
    )


class UserIn(BaseModel):
    email: str
    password: str


@router.post("/users")
def create_user(body: UserIn, db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)) -> dict:
    """Admins add designer accounts (there is no public sign-up in V1)."""
    email = body.email.strip().lower()
    if "@" not in email or len(body.password) < 8:
        raise HTTPException(400, "Give a valid email and a password of at least 8 characters.")
    if db.execute("select 1 from users where email = ?", (email,)).fetchone():
        raise HTTPException(409, "A user with this email already exists.")
    user_id = db.execute(
        "insert into users (email, password_hash, role) values (?, ?, 'user')", (email, hash_password(body.password))
    ).lastrowid
    return {"id": user_id, "email": email, "role": "user"}


@router.get("/users")
def list_users(db: sqlite3.Connection = Depends(get_db), admin=Depends(require_admin)) -> list[dict]:
    return [dict(r) for r in db.execute("select id, email, role from users order by id").fetchall()]
