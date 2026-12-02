"""Downloadable templates (furniture list)."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from .. import furniture_list
from ..security import current_user

router = APIRouter(prefix="/templates", tags=["templates"])

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/furniture-list.{ext}")
def furniture_template(ext: str, user=Depends(current_user)) -> Response:
    if ext == "xlsx":
        body, media = furniture_list.template_xlsx(), XLSX_TYPE
    elif ext == "csv":
        body, media = furniture_list.template_csv().encode("utf-8"), "text/csv"
    else:
        raise HTTPException(404, "Template not found.")
    headers = {"Content-Disposition": f'attachment; filename="furniture-list.{ext}"'}
    return Response(body, media_type=media, headers=headers)
