"""Projects. Creating a project also creates its first job (as a draft)."""
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import get_db, now
from ..jobs import user_status
from ..security import current_user

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectIn(BaseModel):
    name: str


@router.post("")
def create_project(
    body: ProjectIn,
    db: sqlite3.Connection = Depends(get_db),
    user: sqlite3.Row = Depends(current_user),
) -> dict:
    name = body.name.strip()[:120]
    if not name:
        raise HTTPException(400, "Please give the project a name.")
    created = now()
    project_id = db.execute(
        "insert into projects (user_id, name, created) values (?, ?, ?)", (user["id"], name, created)
    ).lastrowid
    job_id = db.execute(
        "insert into jobs (project_id, status, created) values (?, 'draft', ?)", (project_id, created)
    ).lastrowid
    return {"id": project_id, "name": name, "created": created, "job_id": job_id}


@router.get("")
def list_projects(
    db: sqlite3.Connection = Depends(get_db),
    user: sqlite3.Row = Depends(current_user),
) -> list[dict]:
    """The user's own projects, newest first, with their latest job."""
    rows = db.execute(
        """select p.id, p.name, p.created, j.id as job_id, j.status,
                  (select f.id from files f where f.job_id = j.id and f.kind = 'output' and f.type = 'render'
                   order by f.name = 'front.png' desc, f.id limit 1) as cover_id
           from projects p
           left join jobs j on j.id = (select max(id) from jobs where project_id = p.id)
           where p.user_id = ? order by p.id desc""",
        (user["id"],),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "created": r["created"],
            "job_id": r["job_id"],
            "status": user_status(r["status"]) if r["status"] else None,
            # a picture for the project card: the front render, once the result can be seen
            "cover_file_id": r["cover_id"] if r["status"] == "ready" else None,
        }
        for r in rows
    ]
