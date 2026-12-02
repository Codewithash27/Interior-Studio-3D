"""Automatic build: Start -> queue -> build_job -> ready (or failed). The 3D program is faked here."""
import io
import os
import shutil
import sqlite3
import zipfile
from pathlib import Path

import pytest

from app import config
from app.builder import build_queue, run
from app.db import add_missing_columns
from scripts.make_sample_rooms import make_dxf
from scripts.rooms_data import KITCHEN

from .conftest import GLB, PNG, new_job, upload

ROOT = Path(__file__).resolve().parents[2]


def fake_blender(room_json, out_dir, log_path):
    """Writes the files the real build writes."""
    out = Path(out_dir)
    (out / "renders").mkdir(parents=True)
    (out / "model.glb").write_bytes(GLB)
    (out / "project.blend").write_bytes(b"BLENDER-v300" + b"\0" * 8)
    (out / "model.fbx").write_bytes(b"Kaydara FBX Binary  \0")
    for name in ("front", "top"):
        (out / "renders" / f"{name}.png").write_bytes(PNG)
    with open(log_path, "a") as f:
        f.write("Some program banner line\n[build] built 13 furniture items\n")


def started_kitchen(client, user, tmp_path, dxf_bytes=None):
    path = tmp_path / "KITCHEN_PLAN.dxf"
    make_dxf(KITCHEN, path)
    job_id = new_job(client, user, "Kitchen")
    upload(client, user, job_id, ("KITCHEN_PLAN.dxf", dxf_bytes or path.read_bytes()))
    assert client.post(f"/jobs/{job_id}/start", headers=user).status_code == 200
    return job_id


def test_start_puts_job_in_build_queue(client, user, tmp_path):
    job_id = started_kitchen(client, user, tmp_path)
    assert client.queued == [job_id]


def test_build_makes_result_visible_without_approval(client, user, admin, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "run_blender", fake_blender)
    job_id = started_kitchen(client, user, tmp_path)
    assert run.build_job(job_id) is True

    job = client.get(f"/jobs/{job_id}", headers=user).json()
    assert job["status"] == "ready"
    names = sorted(f["name"] for f in job["outputs"])
    assert names == ["front.png", "model.fbx", "model.glb", "project.blend", "top.png"]
    assert job["notes"] == []  # the kitchen drawing reads cleanly

    z = client.get(f"/jobs/{job_id}/outputs.zip", headers=user)
    assert z.status_code == 200
    assert sorted(zipfile.ZipFile(io.BytesIO(z.content)).namelist()) == [
        "model.fbx", "model.glb", "project.blend", "renders/front.png", "renders/top.png"]

    detail = client.get(f"/admin/jobs/{job_id}", headers=admin).json()
    assert detail["build_log"][0] == "[build] built 13 furniture items"  # other program lines left out
    assert any(line.endswith("ready: 5 result files") for line in detail["build_log"])
    assert (config.STORAGE_DIR / "jobs" / str(job_id) / "build" / "room.json").is_file()


def test_rebuild_replaces_old_results(client, user, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "run_blender", fake_blender)
    job_id = started_kitchen(client, user, tmp_path)
    run.build_job(job_id)
    run.build_job(job_id)
    outputs = client.get(f"/jobs/{job_id}", headers=user).json()["outputs"]
    assert len(outputs) == 5  # not doubled


def test_drawing_without_walls_fails_with_reason(client, user, tmp_path, monkeypatch):
    import ezdxf

    doc = ezdxf.new()
    doc.modelspace().add_line((0, 0), (1000, 0))
    path = tmp_path / "no_walls.dxf"
    doc.saveas(path)
    monkeypatch.setattr(run, "run_blender", fake_blender)
    job_id = started_kitchen(client, user, tmp_path, dxf_bytes=path.read_bytes())
    assert run.build_job(job_id) is False
    job = client.get(f"/jobs/{job_id}", headers=user).json()
    assert job["status"] == "failed"
    assert "No room outline found" in job["error"]
    assert job["outputs"] == []
    assert client.get(f"/jobs/{job_id}/outputs.zip", headers=user).status_code == 404


def test_build_program_problem_fails_with_short_reason(client, user, tmp_path, monkeypatch):
    def too_slow(*a):
        raise run.BuildError("Building the 3D design took too long.")

    monkeypatch.setattr(run, "run_blender", too_slow)
    job_id = started_kitchen(client, user, tmp_path)
    run.build_job(job_id)
    job = client.get(f"/jobs/{job_id}", headers=user).json()
    assert (job["status"], job["error"]) == ("failed", "Building the 3D design took too long.")


def test_unexpected_error_does_not_leak_details(client, user, tmp_path, monkeypatch):
    def broken(*a):
        raise KeyError("secret internal detail")

    monkeypatch.setattr(run, "run_blender", broken)
    job_id = started_kitchen(client, user, tmp_path)
    run.build_job(job_id)
    error = client.get(f"/jobs/{job_id}", headers=user).json()["error"]
    assert error == "Something went wrong while building the 3D design."


def test_rebuild_route(client, user, admin, tmp_path, monkeypatch):
    job_id = started_kitchen(client, user, tmp_path)
    monkeypatch.setattr(config, "builder_ready", lambda: False)
    assert client.post(f"/admin/jobs/{job_id}/rebuild", headers=admin).status_code == 409
    monkeypatch.setattr(config, "builder_ready", lambda: True)
    r = client.post(f"/admin/jobs/{job_id}/rebuild", headers=admin)
    assert r.status_code == 200 and r.json()["status"] == "received"
    assert client.queued == [job_id, job_id]
    assert client.post(f"/admin/jobs/{job_id}/rebuild", headers=user).status_code == 403


def test_mark_ready_after_manual_upload(client, user, admin, tmp_path):
    job_id = started_kitchen(client, user, tmp_path)
    client.post(f"/admin/jobs/{job_id}/outputs", files=[("files", ("model.glb", GLB))], headers=admin)
    assert client.post(f"/admin/jobs/{job_id}/approve", headers=admin).json()["status"] == "ready"


def test_old_database_gets_new_columns(tmp_path):
    con = sqlite3.connect(tmp_path / "old.db")
    con.execute("create table jobs (id integer primary key, status text)")
    add_missing_columns(con)
    cols = {r[1] for r in con.execute("pragma table_info(jobs)")}
    assert {"error", "notes"} <= cols


@pytest.mark.skipif(not (os.getenv("RUN_BLENDER_TESTS") and config.builder_ready()),
                    reason="set RUN_BLENDER_TESTS=1 (and BLENDER_PATH) to run the real 3D build")
def test_real_build_of_the_kitchen(tmp_path):
    from app.builder.room import make_room
    import json

    dxf = tmp_path / "k.dxf"
    make_dxf(KITCHEN, dxf)
    room_json = tmp_path / "room.json"
    room_json.write_text(json.dumps(make_room(dxf)))
    run.run_blender(room_json, tmp_path / "out", tmp_path / "build.log")
    out = tmp_path / "out"
    assert (out / "model.glb").read_bytes()[:4] == b"glTF"
    from app.storage import _looks_valid

    assert _looks_valid(".blend", (out / "project.blend").read_bytes()[:512])  # Blender 5 saves it compressed
    assert (out / "model.fbx").is_file()
    assert len(list((out / "renders").glob("*.png"))) == 7
    shutil.rmtree(out)


def test_project_list_has_cover_picture_when_ready(client, user, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "run_blender", fake_blender)
    job_id = started_kitchen(client, user, tmp_path)
    assert client.get("/projects", headers=user).json()[0]["cover_file_id"] is None
    run.build_job(job_id)
    cover = client.get("/projects", headers=user).json()[0]["cover_file_id"]
    outputs = client.get(f"/jobs/{job_id}", headers=user).json()["outputs"]
    assert cover == next(f["id"] for f in outputs if f["name"] == "front.png")
