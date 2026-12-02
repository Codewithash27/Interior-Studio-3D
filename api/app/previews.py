"""DXF previews: made once in a separate process, then kept next to the job files."""
import subprocess
import sys
import threading
from pathlib import Path

from . import storage

TIMEOUT_S = 120
API_DIR = Path(__file__).resolve().parents[1]
_locks: dict[int, threading.Lock] = {}
_locks_guard = threading.Lock()


class PreviewError(Exception):
    pass


def preview_path(job_id: int, file_id: int) -> Path:
    return storage.job_dir(job_id, "previews") / f"{file_id}.png"


def _lock(file_id: int) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(file_id, threading.Lock())


def make_preview(job_id: int, file_id: int, src: Path) -> Path:
    """Return the preview PNG, making it first if needed. Raises PreviewError."""
    dest = preview_path(job_id, file_id)
    failed = dest.with_suffix(".failed")  # remembers a failure so we do not retry every time
    with _lock(file_id):  # one render per file at a time
        if dest.is_file():
            return dest
        if failed.is_file():
            raise PreviewError(failed.read_text())
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.stem + ".part.png")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "app.dxf_preview", str(src), str(tmp)],
                cwd=API_DIR,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_S,
            )
            ok = result.returncode == 0 and tmp.is_file()
            message = "This drawing could not be previewed."
        except subprocess.TimeoutExpired:
            ok, message = False, "The drawing is too large to preview."
        if not ok:
            tmp.unlink(missing_ok=True)
            failed.write_text(message)
            raise PreviewError(message)
        tmp.replace(dest)
        return dest


def warm(job_id: int, file_id: int, src: Path) -> None:
    """Background task after upload: make the preview so it is ready when asked."""
    try:
        make_preview(job_id, file_id, src)
    except PreviewError:
        pass  # the error is shown when the preview is requested


def remove(job_id: int, file_id: int) -> None:
    path = preview_path(job_id, file_id)
    path.unlink(missing_ok=True)
    path.with_suffix(".failed").unlink(missing_ok=True)
