from fastapi.testclient import TestClient

from app.main import SESSION_COOKIE, SESSION_TOKEN, app


def test_login_accepts_hardcoded_credentials() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/login", json={"username": "user", "password": "password"}
    )

    assert response.status_code == 200
    assert response.json() == {"authenticated": True, "username": "user"}
    assert client.cookies.get(SESSION_COOKIE) == SESSION_TOKEN


def test_login_rejects_invalid_credentials() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/login", json={"username": "user", "password": "wrong"}
    )

    assert response.status_code == 401
    assert client.cookies.get(SESSION_COOKIE) is None


def test_session_reports_authentication_state() -> None:
    client = TestClient(app)

    assert client.get("/api/session").json() == {"authenticated": False}

    client.post("/api/login", json={"username": "user", "password": "password"})

    assert client.get("/api/session").json() == {
        "authenticated": True,
        "username": "user",
    }


def test_logout_clears_session() -> None:
    client = TestClient(app)
    client.post("/api/login", json={"username": "user", "password": "password"})

    response = client.post("/api/logout")

    assert response.status_code == 200
    assert response.json() == {"authenticated": False}
    assert client.get("/api/session").json() == {"authenticated": False}
