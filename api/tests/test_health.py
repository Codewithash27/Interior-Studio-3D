def test_health(client):
    """Uses the test client (temporary database and storage), never the real app.db."""
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] is True
    assert body["storage"] is True
    assert "builder" in body
