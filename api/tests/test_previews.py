from pathlib import Path

from .conftest import PDF, make_user, new_job, upload

SAMPLE = Path(__file__).resolve().parents[2] / "samples" / "MASTER_BEDROOM_PLAN__ELEVATION__FALSE_CEILING.dxf"


def test_dxf_preview_of_sample(client, user):
    job_id = new_job(client, user)
    file_id = upload(client, user, job_id, (SAMPLE.name, SAMPLE.read_bytes())).json()[0]["id"]
    r = client.get(f"/files/{file_id}/preview", headers=user)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "image/png"
    assert r.content.startswith(b"\x89PNG")
    width = int.from_bytes(r.content[16:20], "big")
    height = int.from_bytes(r.content[20:24], "big")
    assert max(width, height) == 2400  # cropped to the drawing, longest side 2400 px
    # second request comes from the saved preview
    assert client.get(f"/files/{file_id}/preview", headers=user).content == r.content


def test_broken_dxf_gives_clear_error(client, user):
    job_id = new_job(client, user)
    broken = b"  0\nSECTION\n  2\nENTITIES\nthis is not a drawing"
    file_id = upload(client, user, job_id, ("broken.dxf", broken)).json()[0]["id"]
    r = client.get(f"/files/{file_id}/preview", headers=user)
    assert r.status_code == 422
    assert "could not be previewed" in r.json()["detail"]
    # the failure is remembered: second answer is the same, without rendering again
    r2 = client.get(f"/files/{file_id}/preview", headers=user)
    assert r2.status_code == 422 and r2.json() == r.json()


def test_preview_only_for_drawings(client, user):
    job_id = new_job(client, user)
    file_id = upload(client, user, job_id, ("design.pdf", PDF)).json()[0]["id"]
    assert client.get(f"/files/{file_id}/preview", headers=user).status_code == 400


def test_preview_not_for_other_users(client, admin, user):
    job_id = new_job(client, user)
    file_id = upload(client, user, job_id, ("broken.dxf", b"  0\nSECTION\n")).json()[0]["id"]
    other = make_user(client, admin, "other@test.local")
    assert client.get(f"/files/{file_id}/preview", headers=other).status_code == 404
