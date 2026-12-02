"""End to end with the real sample files and generated dummy outputs:
designer uploads and starts, admin builds (dummy) and approves, designer sees the result."""
import io
import zipfile
from pathlib import Path

from scripts.make_dummy_outputs import main as make_dummy_outputs

from .conftest import make_user

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
INPUTS = [
    "MASTER_BEDROOM_PLAN__ELEVATION__FALSE_CEILING.dxf",
    "MASTER_BEDROOM_PLAN__ELEVATION.pdf",
    "MASTER_BEDROOM_FALSE_CEILING_PLAN.pdf",
]


def test_full_flow_with_sample_files(client, admin, tmp_path):
    designer = make_user(client, admin, "e2e@test.local")

    # 1. designer: new project, upload the sample files, preview the drawing, start
    job_id = client.post("/projects", json={"name": "Master bedroom"}, headers=designer).json()["job_id"]
    files = [("files", (n, (SAMPLES / n).read_bytes())) for n in INPUTS]
    r = client.post(f"/jobs/{job_id}/files", files=files, headers=designer)
    assert r.status_code == 200, r.text
    drawing = next(f for f in r.json() if f["type"] == "drawing")
    preview = client.get(f"/files/{drawing['id']}/preview", headers=designer)
    assert preview.status_code == 200 and preview.content.startswith(b"\x89PNG")
    assert client.post(f"/jobs/{job_id}/start", headers=designer).json()["status"] == "received"

    # 2. admin: sees the job, downloads the inputs, marks it building
    assert job_id in [j["id"] for j in client.get("/admin/jobs?status=received", headers=admin).json()]
    z = client.get(f"/admin/jobs/{job_id}/inputs.zip", headers=admin)
    assert sorted(zipfile.ZipFile(io.BytesIO(z.content)).namelist()) == sorted(INPUTS)
    client.post(f"/admin/jobs/{job_id}/status", json={"status": "building"}, headers=admin)

    # 3. admin: uploads the (dummy) results and sets review
    out = tmp_path / "out"
    make_dummy_outputs(str(out))
    uploads = [p for p in out.rglob("*") if p.is_file()]
    r = client.post(
        f"/admin/jobs/{job_id}/outputs",
        files=[("files", (p.name, p.read_bytes())) for p in uploads],
        headers=admin,
    )
    assert r.status_code == 200, r.text
    assert len(r.json()) == 10  # 7 renders + model.glb + project.blend + model.fbx
    client.post(f"/admin/jobs/{job_id}/status", json={"status": "review"}, headers=admin)

    # designer still sees nothing of the result
    job = client.get(f"/jobs/{job_id}", headers=designer).json()
    assert job["status"] == "building" and job["outputs"] == []

    # 4. admin approves -> designer sees and downloads everything
    assert client.post(f"/admin/jobs/{job_id}/approve", headers=admin).json()["status"] == "ready"
    job = client.get(f"/jobs/{job_id}", headers=designer).json()
    assert job["status"] == "ready"
    assert {f["name"] for f in job["outputs"]} >= {"model.glb", "project.blend", "model.fbx", "front.png", "top.png"}
    for f in job["outputs"]:
        d = client.get(f"/files/{f['id']}", headers=designer)
        assert d.status_code == 200 and len(d.content) == f["size"]
    assert client.get("/projects", headers=designer).json()[0]["status"] == "ready"
