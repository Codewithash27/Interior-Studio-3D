from app.security import hash_password, verify_password

from .conftest import ADMIN


def test_password_hash_roundtrip():
    stored = hash_password("secret-123")
    assert "secret-123" not in stored
    assert verify_password("secret-123", stored)
    assert not verify_password("wrong", stored)


def test_admin_login_from_env(client):
    r = client.post("/auth/login", json={"email": ADMIN[0], "password": ADMIN[1]})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "admin"


def test_wrong_password(client):
    r = client.post("/auth/login", json={"email": ADMIN[0], "password": "nope"})
    assert r.status_code == 401


def test_routes_need_token(client):
    assert client.get("/projects").status_code == 401
    assert client.get("/projects", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_me(client, user):
    r = client.get("/auth/me", headers=user)
    assert r.json()["role"] == "user"


def test_user_cannot_use_admin_routes(client, user):
    assert client.get("/admin/jobs", headers=user).status_code == 403
    assert client.post("/admin/users", json={"email": "x@y.z", "password": "12345678"}, headers=user).status_code == 403
