from app import config

from .conftest import DXF, JPG, PDF, PNG, make_user, new_job, upload


def test_project_and_draft_job(client, user):
    job_id = new_job(client, user)
    projects = client.get("/projects", headers=user).json()
    assert projects[0]["job_id"] == job_id and projects[0]["status"] == "draft"


def test_upload_valid_files(client, user):
    job_id = new_job(client, user)
    r = upload(client, user, job_id, ("plan.dxf", DXF), ("design.pdf", PDF), ("ref.jpg", JPG), ("ref2.png", PNG))
    assert r.status_code == 200, r.text
    assert [f["type"] for f in r.json()] == ["drawing", "pdf", "image", "image"]
    job = client.get(f"/jobs/{job_id}", headers=user).json()
    assert len(job["inputs"]) == 4


def test_upload_rejects_wrong_extension(client, user):
    job_id = new_job(client, user)
    r = upload(client, user, job_id, ("virus.exe", b"MZ..."))
    assert r.status_code == 415


def test_upload_rejects_fake_content(client, user):
    job_id = new_job(client, user)
    r = upload(client, user, job_id, ("fake.pdf", b"not a pdf at all"))
    assert r.status_code == 415


def test_upload_rejects_too_big(client, user, monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 1)
    job_id = new_job(client, user)
    r = upload(client, user, job_id, ("big.pdf", PDF + b"x" * (1024 * 1024 + 10)))
    assert r.status_code == 413
    assert client.get(f"/jobs/{job_id}", headers=user).json()["inputs"] == []


def test_filename_is_sanitised(client, user):
    job_id = new_job(client, user)
    r = upload(client, user, job_id, ("../../evil.pdf", PDF))
    assert r.json()[0]["name"] == "evil.pdf"


def test_remove_file_before_start(client, user):
    job_id = new_job(client, user)
    file_id = upload(client, user, job_id, ("design.pdf", PDF)).json()[0]["id"]
    assert client.delete(f"/jobs/{job_id}/files/{file_id}", headers=user).status_code == 200
    assert client.get(f"/jobs/{job_id}", headers=user).json()["inputs"] == []


def test_start_needs_drawing(client, user):
    job_id = new_job(client, user)
    upload(client, user, job_id, ("design.pdf", PDF))
    assert client.post(f"/jobs/{job_id}/start", headers=user).status_code == 400
    upload(client, user, job_id, ("plan.dxf", DXF))
    r = client.post(f"/jobs/{job_id}/start", headers=user)
    assert r.status_code == 200 and r.json()["status"] == "received"
    # no more changes after start
    assert upload(client, user, job_id, ("more.pdf", PDF)).status_code == 409
    assert client.post(f"/jobs/{job_id}/start", headers=user).status_code == 409


def test_user_cannot_see_other_users_jobs(client, admin, user):
    job_id = new_job(client, user)
    file_id = upload(client, user, job_id, ("plan.dxf", DXF)).json()[0]["id"]
    other = make_user(client, admin, "other@test.local")
    assert client.get(f"/jobs/{job_id}", headers=other).status_code == 404
    assert client.get(f"/files/{file_id}", headers=other).status_code == 404
    assert upload(client, other, job_id, ("x.pdf", PDF)).status_code == 404
    assert client.post(f"/jobs/{job_id}/start", headers=other).status_code == 404
    assert client.delete(f"/jobs/{job_id}/files/{file_id}", headers=other).status_code == 404
    assert client.get("/projects", headers=other).json() == []
