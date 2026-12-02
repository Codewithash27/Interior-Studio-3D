"""Shared job helpers: access checks and what each role may see."""
import json
import sqlite3

from fastapi import HTTPException


def is_admin(user: sqlite3.Row) -> bool:
    return user["role"] == "admin"


def get_job(db: sqlite3.Connection, job_id: int, user: sqlite3.Row) -> sqlite3.Row:
    """Load a job. Users only get their own jobs (404 otherwise, so ids do not leak)."""
    job = db.execute(
        """select j.*, p.user_id, p.name as project_name
           from jobs j join projects p on p.id = j.project_id where j.id = ?""",
        (job_id,),
    ).fetchone()
    if job is None or (not is_admin(user) and job["user_id"] != user["id"]):
        raise HTTPException(404, "Job not found.")
    return job


def user_status(status: str) -> str:
    """Users do not see the internal review step: it still reads as building."""
    return "building" if status == "review" else status


def can_see_outputs(job: sqlite3.Row, user: sqlite3.Row) -> bool:
    return is_admin(user) or job["status"] == "ready"


def file_view(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "kind": row["kind"],
        "type": row["type"],
        "name": row["name"],
        "size": row["size"],
        "created": row["created"],
    }


def job_view(db: sqlite3.Connection, job: sqlite3.Row, user: sqlite3.Row) -> dict:
    files = db.execute("select * from files where job_id = ? order by id", (job["id"],)).fetchall()
    show_outputs = can_see_outputs(job, user)
    data = {
        "id": job["id"],
        "project_id": job["project_id"],
        "project_name": job["project_name"],
        "status": job["status"] if is_admin(user) else user_status(job["status"]),
        "created": job["created"],
        "started": job["started"],
        "finished": job["finished"] if show_outputs else None,
        "inputs": [file_view(f) for f in files if f["kind"] == "input"],
        "outputs": [file_view(f) for f in files if f["kind"] == "output"] if show_outputs else [],
    }
    # build notes (what was found in the drawing) once ready; the reason when it failed
    data["notes"] = json.loads(job["notes"]) if show_outputs and job["notes"] else []
    data["error"] = job["error"] if job["status"] == "failed" else None
    if is_admin(user):
        data["user_id"] = job["user_id"]
        data["approved_by"] = job["approved_by"]
    return data
