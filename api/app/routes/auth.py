"""Login and current user."""
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import get_db
from ..security import create_token, current_user, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: LoginIn, db: sqlite3.Connection = Depends(get_db)) -> dict:
    user = db.execute("select * from users where email = ?", (body.email.strip(),)).fetchone()
    if user is None or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(401, "Wrong email or password.")
    return {
        "token": create_token(user["id"]),
        "user": {"id": user["id"], "email": user["email"], "role": user["role"]},
    }


@router.get("/me")
def me(user: sqlite3.Row = Depends(current_user)) -> dict:
    return {"id": user["id"], "email": user["email"], "role": user["role"]}
