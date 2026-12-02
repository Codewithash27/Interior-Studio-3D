"""Build queue: one background worker runs the 3D builds one after another."""
import queue
import threading

from .. import config
from ..db import connect

_jobs: "queue.Queue[int]" = queue.Queue()
_waiting: set[int] = set()
_lock = threading.Lock()
_worker = None


def enqueue(job_id: int) -> bool:
    """Add a job to the queue (once). Returns False when automatic building is off."""
    if not config.builder_ready():
        return False
    with _lock:
        if job_id in _waiting:
            return True
        _waiting.add(job_id)
    _jobs.put(job_id)
    _start_worker()
    return True


def _start_worker():
    global _worker
    with _lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_loop, name="build-worker", daemon=True)
            _worker.start()


def _loop():
    from .run import build_job  # imported here so tests can replace it

    while True:
        job_id = _jobs.get()
        with _lock:
            _waiting.discard(job_id)
        try:
            build_job(job_id)
        except Exception:
            pass  # build_job records its own failures
        finally:
            _jobs.task_done()


def resume_unfinished() -> int:
    """On start: queue jobs that were waiting or building when the server stopped."""
    with connect() as con:
        ids = [r[0] for r in con.execute(
            "select id from jobs where status in ('received', 'building') and started is not null order by id")]
    for job_id in ids:
        enqueue(job_id)
    return len(ids)
