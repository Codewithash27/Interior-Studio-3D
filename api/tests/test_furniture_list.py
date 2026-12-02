import io

import openpyxl

from app import furniture_list

from .conftest import make_user, new_job, upload

CSV = b"item,width_mm,depth_mm,height_mm,x_mm,y_mm,rotation,colour\nsofa,2300,950,850,300,900,90,taupe\n\n"


def xlsx_bytes(rows) -> bytes:
    wb = openpyxl.Workbook()
    for r in rows:
        wb.active.append(r)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def test_template_downloads(client, user):
    x = client.get("/templates/furniture-list.xlsx", headers=user)
    assert x.status_code == 200 and x.content.startswith(b"PK")
    wb = openpyxl.load_workbook(io.BytesIO(x.content))
    assert [c.value for c in wb.worksheets[0][1]] == furniture_list.COLUMNS
    assert "How to fill" in wb.sheetnames
    c = client.get("/templates/furniture-list.csv", headers=user)
    assert c.status_code == 200 and c.text.startswith("item,width_mm")
    assert client.get("/templates/furniture-list.exe", headers=user).status_code == 404
    assert client.get("/templates/furniture-list.csv").status_code == 401


def test_upload_csv_and_see_table(client, user):
    job_id = new_job(client, user)
    r = upload(client, user, job_id, ("furniture.csv", CSV))
    assert r.status_code == 200 and r.json()[0]["type"] == "furniture"
    table = client.get(f"/files/{r.json()[0]['id']}/table", headers=user).json()
    assert table["columns"][0] == "item"
    assert table["rows"] == [["sofa", "2300", "950", "850", "300", "900", "90", "taupe"]]  # empty line skipped


def test_upload_xlsx_and_see_table(client, user):
    job_id = new_job(client, user)
    data = xlsx_bytes([furniture_list.COLUMNS, ["bed", 1900, 2100, None, 0, 0, 0, "oak"]])
    r = upload(client, user, job_id, ("list.xlsx", data))
    assert r.status_code == 200, r.text
    table = client.get(f"/files/{r.json()[0]['id']}/table", headers=user).json()
    assert table["rows"] == [["bed", "1900", "2100", "", "0", "0", "0", "oak"]]


def test_formulas_are_not_run(client, user):
    job_id = new_job(client, user)
    data = xlsx_bytes([["item", "width_mm"], ["sofa", "=1+1"]])  # saved without a cached value
    file_id = upload(client, user, job_id, ("f.xlsx", data)).json()[0]["id"]
    rows = client.get(f"/files/{file_id}/table", headers=user).json()["rows"]
    assert rows == [["sofa", ""]]  # no value computed on the server


def test_fake_files_rejected(client, user):
    job_id = new_job(client, user)
    assert upload(client, user, job_id, ("list.xlsx", b"not a zip")).status_code == 415
    assert upload(client, user, job_id, ("list.csv", b"\x00\x01binary")).status_code == 415


def test_broken_xlsx_gives_clear_error(client, user):
    job_id = new_job(client, user)
    file_id = upload(client, user, job_id, ("broken.xlsx", b"PK\x03\x04not really excel")).json()[0]["id"]
    r = client.get(f"/files/{file_id}/table", headers=user)
    assert r.status_code == 422 and "could not be read" in r.json()["detail"]


def test_table_only_for_owner(client, admin, user):
    job_id = new_job(client, user)
    file_id = upload(client, user, job_id, ("furniture.csv", CSV)).json()[0]["id"]
    other = make_user(client, admin, "other@test.local")
    assert client.get(f"/files/{file_id}/table", headers=other).status_code == 404
    assert client.get(f"/files/{file_id}/table", headers=admin).status_code == 200
