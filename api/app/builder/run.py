"""Run one automatic 3D build for a job: drawing + list -> room.json -> Blender -> result files.

Each build has its own folder storage/jobs/<id>/build/ (room.json, build.log, Blender output).
On success the result files replace the job's outputs and the job becomes ready.
On any problem the job becomes failed with a short reason for the designer.
"""
import json
import shutil
import subprocess
from pathlib import Path

from .. import config, storage
from ..db import connect, now
from .dxf_reader import ReadError
from .room import make_room

SCRIPT = Path(__file__).resolve().parents[2] / "builder_blender" / "build_room.py"
OUTPUT_TYPES = {"model.glb": "model", "project.blend": "project", "model.fbx": "fbx"}


class BuildError(Exception):
    """A problem the designer can understand (shown on the status screen)."""


def run_blender(room_json: Path, out_dir: Path, log_path: Path) -> None:
    """Start the 3D build in the background with a time limit; its messages go to build.log."""
    cmd = [config.BLENDER_PATH, "--background", "--factory-startup", "--python-exit-code", "1",
           "--python", str(SCRIPT), "--", str(room_json), str(out_dir)]
    with open(log_path, "a", encoding="utf-8", errors="replace") as log:
        try:
            result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=config.BUILD_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            raise BuildError("Building the 3D design took too long.")
        except OSError:
            raise BuildError("The 3D build could not start on the server.")
    if result.returncode != 0:
        raise BuildError("The 3D build stopped with an error.")


def _inputs(con, job_id):
    rows = con.execute("select * from files where job_id = ? and kind = 'input' order by id", (job_id,)).fetchall()
    drawings = [storage.abs_path(r["path"]) for r in rows if r["type"] == "drawing"]
    lists = [storage.abs_path(r["path"]) for r in rows if r["type"] == "furniture"]
    if not drawings:
        raise BuildError("No drawing (DXF) was uploaded.")
    return drawings[0], lists


def _replace_outputs(con, job_id, out_dir: Path) -> int:
    """Move the new result files into the job's output folder and list them in the database."""
    old = con.execute("select path from files where job_id = ? and kind = 'output'", (job_id,)).fetchall()
    for row in old:
        storage.abs_path(row["path"]).unlink(missing_ok=True)
    con.execute("delete from files where job_id = ? and kind = 'output'", (job_id,))
    dest = storage.job_dir(job_id, "output")
    (dest / "renders").mkdir(parents=True, exist_ok=True)
    found = [(out_dir / name, dest / name, ftype) for name, ftype in OUTPUT_TYPES.items()]
    found += [(p, dest / "renders" / p.name, "render") for p in sorted((out_dir / "renders").glob("*.png"))]
    count = 0
    for src, target, ftype in found:
        if not src.is_file():
            continue
        shutil.move(str(src), target)
        con.execute(
            "insert into files (job_id, kind, type, name, path, size, created) values (?, 'output', ?, ?, ?, ?, ?)",
            (job_id, ftype, target.name, storage.rel_path(target), target.stat().st_size, now()),
        )
        count += 1
    return count


def build_job(job_id: int) -> bool:
    """Run the whole build for one job. Returns True when the job is ready."""
    work = storage.job_dir(job_id, "build")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    log_path = work / "build.log"
    with connect() as con:
        con.execute("update jobs set status = 'building', error = null, notes = null, finished = null where id = ?",
                    (job_id,))
    try:
        with connect() as con:
            drawing, lists = _inputs(con, job_id)
        try:
            room = make_room(drawing, lists)
        except ReadError as e:
            raise BuildError(str(e))
        room_json = work / "room.json"
        room_json.write_text(json.dumps(room, indent=2), encoding="utf-8")
        run_blender(room_json, work / "out", log_path)
        with connect() as con:
            if not (work / "out" / "model.glb").is_file():
                raise BuildError("The 3D build finished without a 3D model.")
            count = _replace_outputs(con, job_id, work / "out")
            con.execute("update jobs set status = 'ready', finished = ?, notes = ? where id = ?",
                        (now(), json.dumps(room["notes"]), job_id))
        _log(log_path, f"ready: {count} result files")
        return True
    except BuildError as e:
        _fail(job_id, str(e), log_path)
    except Exception as e:  # unexpected: keep the details in the log, show a short reason
        _log(log_path, f"unexpected error: {type(e).__name__}: {e}")
        _fail(job_id, "Something went wrong while building the 3D design.", log_path)
    return False


def _fail(job_id, reason, log_path):
    _log(log_path, f"failed: {reason}")
    with connect() as con:
        con.execute("update jobs set status = 'failed', finished = ?, error = ? where id = ?", (now(), reason, job_id))


def _log(path: Path, line: str):
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{now()}] {line}\n")
