import io
import zipfile

from .conftest import BLEND, DXF, FBX, GLB, PDF, PNG, new_job, upload


def started_job(client, user) -> int:
    job_id = new_job(client, user)
    upload(client, user, job_id, ("plan.dxf", DXF), ("design.pdf", PDF))
    assert client.post(f"/jobs/{job_id}/start", headers=user).status_code == 200
    return job_id


def outputs(client, admin, job_id, *files):
    return client.post(
        f"/admin/jobs/{job_id}/outputs",
        files=[("files", (name, data)) for name, data in files],
        headers=admin,
    )


def test_admin_sees_started_jobs_only(client, admin, user):
    new_job(client, user, "Draft only")
    job_id = started_job(client, user)
    jobs = client.get("/admin/jobs", headers=admin).json()
    assert [j["id"] for j in jobs] == [job_id]
    assert jobs[0]["email"] == "designer@test.local"


def test_full_flow_result_hidden_until_approve(client, admin, user):
    job_id = started_job(client, user)

    assert client.post(f"/admin/jobs/{job_id}/status", json={"status": "building"}, headers=admin).status_code == 200
    r = outputs(client, admin, job_id, ("front.png", PNG), ("top.png", PNG), ("x.glb", GLB), ("p.blend", BLEND), ("m.fbx", FBX))
    assert r.status_code == 200, r.text
    assert sorted(f["name"] for f in r.json()) == ["front.png", "model.fbx", "model.glb", "project.blend", "top.png"]
    assert client.post(f"/admin/jobs/{job_id}/status", json={"status": "review"}, headers=admin).status_code == 200

    # user: still "building", no outputs, cannot download them
    job = client.get(f"/jobs/{job_id}", headers=user).json()
    assert job["status"] == "building" and job["outputs"] == []
    output_id = r.json()[0]["id"]
    assert client.get(f"/files/{output_id}", headers=user).status_code == 404

    # approve -> ready, user sees and downloads outputs
    r = client.post(f"/admin/jobs/{job_id}/approve", headers=admin)
    assert r.status_code == 200 and r.json()["status"] == "ready"
    job = client.get(f"/jobs/{job_id}", headers=user).json()
    assert job["status"] == "ready" and len(job["outputs"]) == 5
    d = client.get(f"/files/{output_id}", headers=user)
    assert d.status_code == 200 and d.content == PNG


def test_output_replaces_same_name(client, admin, user):
    job_id = started_job(client, user)
    outputs(client, admin, job_id, ("a.glb", GLB))
    outputs(client, admin, job_id, ("b.glb", GLB))
    job = client.get(f"/admin/jobs/{job_id}", headers=admin).json()
    assert [f["name"] for f in job["outputs"]] == ["model.glb"]


def test_output_type_checks(client, admin, user):
    job_id = started_job(client, user)
    assert outputs(client, admin, job_id, ("notes.txt", b"hi")).status_code == 415
    assert outputs(client, admin, job_id, ("model.glb", b"not glb")).status_code == 415


def test_approve_needs_outputs(client, admin, user):
    job_id = started_job(client, user)
    client.post(f"/admin/jobs/{job_id}/status", json={"status": "review"}, headers=admin)
    assert client.post(f"/admin/jobs/{job_id}/approve", headers=admin).status_code == 400


def test_status_values(client, admin, user):
    job_id = started_job(client, user)
    assert client.post(f"/admin/jobs/{job_id}/status", json={"status": "ready"}, headers=admin).status_code == 400
    assert client.post(f"/admin/jobs/{job_id}/status", json={"status": "nonsense"}, headers=admin).status_code == 400
    r = client.post(f"/admin/jobs/{job_id}/status", json={"status": "failed"}, headers=admin)
    assert r.json()["status"] == "failed"
    assert client.get(f"/jobs/{job_id}", headers=user).json()["status"] == "failed"


def test_inputs_zip(client, admin, user):
    job_id = started_job(client, user)
    r = client.get(f"/admin/jobs/{job_id}/inputs.zip", headers=admin)
    assert r.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert sorted(names) == ["design.pdf", "plan.dxf"]


def test_old_style_glb_rejected(client, admin, user):
    job_id = started_job(client, user)
    assert outputs(client, admin, job_id, ("model.glb", b"glTF\x01\x00\x00\x00" + b"\x00" * 32)).status_code == 415
