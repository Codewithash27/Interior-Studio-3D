"""Jobs for designers: upload inputs, start, check status, download files."""
import os
import re
import sqlite3
import tempfile
import zipfile

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from .. import furniture_list, previews, storage
from ..builder import build_queue
from ..db import get_db, now
from ..jobs import can_see_outputs, file_view, get_job, is_admin, job_view
from ..security import current_user

router = APIRouter(tags=["jobs"])
MAX_FILES_PER_JOB = 30


@router.get("/jobs/{job_id}")
def read_job(job_id: int, db: sqlite3.Connection = Depends(get_db), user=Depends(current_user)) -> dict:
    return job_view(db, get_job(db, job_id, user), user)


@router.post("/jobs/{job_id}/files")
async def upload_inputs(
    job_id: int,
    files: list[UploadFile],
    background: BackgroundTasks,
    db: sqlite3.Connection = Depends(get_db),
    user=Depends(current_user),
) -> list[dict]:
    job = get_job(db, job_id, user)
    if job["status"] != "draft":
        raise HTTPException(409, "Files can only be added before the job is started.")
    count = db.execute("select count(*) from files where job_id = ? and kind = 'input'", (job_id,)).fetchone()[0]
    if count + len(files) > MAX_FILES_PER_JOB:
        raise HTTPException(400, f"A job can have at most {MAX_FILES_PER_JOB} files.")
    # check all types first so nothing is saved if one file is wrong
    types = [storage.file_type(f, storage.INPUT_TYPES) for f in files]
    saved, written = [], []
    try:
        for upload, (ext, ftype) in zip(files, types):
            dest = storage.unique_path(storage.job_dir(job_id, "input"), storage.safe_name(upload.filename))
            size = await storage.save(upload, dest, ext)
            written.append(dest)
            file_id = db.execute(
                "insert into files (job_id, kind, type, name, path, size, created) values (?, 'input', ?, ?, ?, ?, ?)",
                (job_id, ftype, dest.name, storage.rel_path(dest), size, now()),
            ).lastrowid
            saved.append(file_view(db.execute("select * from files where id = ?", (file_id,)).fetchone()))
            if ftype == "drawing":
                background.add_task(previews.warm, job_id, file_id, dest)
    except Exception:
        # the database rolls back; remove the files saved so far too
        for path in written:
            path.unlink(missing_ok=True)
        raise
    return saved


@router.delete("/jobs/{job_id}/files/{file_id}")
def delete_file(job_id: int, file_id: int, db: sqlite3.Connection = Depends(get_db), user=Depends(current_user)) -> dict:
    job = get_job(db, job_id, user)
    row = db.execute("select * from files where id = ? and job_id = ?", (file_id, job_id)).fetchone()
    if row is None:
        raise HTTPException(404, "File not found.")
    # designers may only remove their inputs before starting; admins may remove anything
    if not is_admin(user) and (row["kind"] != "input" or job["status"] != "draft"):
        raise HTTPException(409, "This file can no longer be removed.")
    storage.abs_path(row["path"]).unlink(missing_ok=True)
    previews.remove(job_id, file_id)
    db.execute("delete from files where id = ?", (file_id,))
    return {"deleted": file_id}


@router.post("/jobs/{job_id}/start")
def start_job(job_id: int, db: sqlite3.Connection = Depends(get_db), user=Depends(current_user)) -> dict:
    job = get_job(db, job_id, user)
    if job["status"] != "draft":
        raise HTTPException(409, "This job has already been started.")
    has_drawing = db.execute(
        "select 1 from files where job_id = ? and kind = 'input' and type = 'drawing'", (job_id,)
    ).fetchone()
    if not has_drawing:
        raise HTTPException(400, "Please add a drawing (DXF) before starting.")
    db.execute("update jobs set status = 'received', started = ? where id = ?", (now(), job_id))
    db.commit()  # save before the build starts in the background
    build_queue.enqueue(job_id)
    return job_view(db, get_job(db, job_id, user), user)


@router.get("/jobs/{job_id}/outputs.zip")
def outputs_zip(job_id: int, db: sqlite3.Connection = Depends(get_db), user=Depends(current_user)):
    """All result files of a ready job in one zip."""
    job = get_job(db, job_id, user)
    if not can_see_outputs(job, user):
        raise HTTPException(404, "The result is not ready yet.")
    rows = db.execute("select * from files where job_id = ? and kind = 'output' order by id", (job_id,)).fetchall()
    if not rows:
        raise HTTPException(404, "This job has no result files.")
    fd, tmp = tempfile.mkstemp(suffix=".zip")
    os.close(fd)
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for r in rows:
            path = storage.abs_path(r["path"])
            if path.is_file():
                zf.write(path, arcname=("renders/" if r["type"] == "render" else "") + r["name"])
    name = re.sub(r"[^A-Za-z0-9]+", "_", job["project_name"]).strip("_") or f"job_{job_id}"
    return FileResponse(tmp, filename=f"{name}_3D_design.zip", media_type="application/zip",
                        background=BackgroundTask(os.remove, tmp))


def _readable_file(db: sqlite3.Connection, file_id: int, user) -> sqlite3.Row:
    """A file the user may read: their own job (or admin); outputs only after approval."""
    row = db.execute("select * from files where id = ?", (file_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "File not found.")
    job = get_job(db, row["job_id"], user)
    if row["kind"] == "output" and not can_see_outputs(job, user):
        raise HTTPException(404, "File not found.")
    return row


@router.get("/files/{file_id}")
def download_file(file_id: int, db: sqlite3.Connection = Depends(get_db), user=Depends(current_user)):
    row = _readable_file(db, file_id, user)
    path = storage.abs_path(row["path"])
    if not path.is_file():
        raise HTTPException(404, "File not found.")
    return FileResponse(path, filename=row["name"])


@router.get("/files/{file_id}/table")
def file_table(file_id: int, db: sqlite3.Connection = Depends(get_db), user=Depends(current_user)) -> dict:
    """A furniture list (xlsx/csv) as a table, for the preview panel."""
    row = _readable_file(db, file_id, user)
    if row["type"] != "furniture":
        raise HTTPException(400, "Tables are shown for furniture lists only.")
    try:
        return furniture_list.read_table(storage.abs_path(row["path"]))
    except furniture_list.ListError as e:
        raise HTTPException(422, str(e))


@router.get("/files/{file_id}/preview")
def file_preview(file_id: int, db: sqlite3.Connection = Depends(get_db), user=Depends(current_user)):
    """PNG preview of a DXF drawing (made on the server, kept for next time)."""
    row = _readable_file(db, file_id, user)
    if row["type"] != "drawing":
        raise HTTPException(400, "Previews are made for drawings only.")
    try:
        path = previews.make_preview(row["job_id"], row["id"], storage.abs_path(row["path"]))
    except previews.PreviewError as e:
        raise HTTPException(422, str(e))
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})
