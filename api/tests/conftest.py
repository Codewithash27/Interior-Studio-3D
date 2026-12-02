"""Test setup: a fresh database and storage folder for every test."""
import os

# set before the app is imported so the real .env is not used for these
os.environ["APP_SECRET"] = "test-secret-0123456789abcdef"
os.environ["ADMIN_EMAIL"] = "admin@test.local"
os.environ["ADMIN_PASSWORD"] = "admin-pass-123"

import pytest
from fastapi.testclient import TestClient

from app import config, previews, security
from app.builder import build_queue
from app.main import app

ADMIN = ("admin@test.local", "admin-pass-123")

# tiny valid-looking files for each type
DXF = b"  0\r\nSECTION\r\n  2\r\nHEADER\r\n  0\r\nENDSEC\r\n  0\r\nEOF\r\n"
PDF = b"%PDF-1.4\n%test\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 32
GLB = b"glTF\x02\x00\x00\x00" + b"\x00" * 32
BLEND = b"BLENDER-v300" + b"\x00" * 32
FBX = b"Kaydara FBX Binary  \x00" + b"\x00" * 32


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "STORAGE_DIR", tmp_path / "storage")
    monkeypatch.setattr(config, "ADMIN_EMAIL", ADMIN[0])
    monkeypatch.setattr(config, "ADMIN_PASSWORD", ADMIN[1])
    monkeypatch.setattr(security, "ITERATIONS", 1000)  # fast hashing in tests
    monkeypatch.setattr(previews, "warm", lambda *a: None)  # no background renders in tests
    queued = []
    monkeypatch.setattr(build_queue, "enqueue", lambda job_id: queued.append(job_id) or True)  # no real builds
    monkeypatch.setattr(build_queue, "resume_unfinished", lambda: 0)
    with TestClient(app) as c:
        c.queued = queued  # job ids that Start/Rebuild put in the build queue
        yield c


def login(client, email, password) -> dict:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture
def admin(client):
    return login(client, *ADMIN)


def make_user(client, admin_headers, email) -> dict:
    r = client.post("/admin/users", json={"email": email, "password": "user-pass-123"}, headers=admin_headers)
    assert r.status_code == 200, r.text
    return login(client, email, "user-pass-123")


@pytest.fixture
def user(client, admin):
    return make_user(client, admin, "designer@test.local")


def new_job(client, headers, name="Bedroom") -> int:
    r = client.post("/projects", json={"name": name}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["job_id"]


def upload(client, headers, job_id, *files):
    """files: (name, bytes) pairs"""
    return client.post(
        f"/jobs/{job_id}/files",
        files=[("files", (name, data)) for name, data in files],
        headers=headers,
    )
