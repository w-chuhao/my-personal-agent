from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_dry_run_message_echoes_valid_message() -> None:
    response = client.post("/api/dry-run/message", json={"message": "Hello"})

    assert response.status_code == 200
    assert response.json() == {"reply": "Received: Hello"}


def test_dry_run_message_accepts_min_and_max_length() -> None:
    min_response = client.post("/api/dry-run/message", json={"message": "a"})
    max_message = "x" * 500
    max_response = client.post("/api/dry-run/message", json={"message": max_message})

    assert min_response.status_code == 200
    assert min_response.json() == {"reply": "Received: a"}
    assert max_response.status_code == 200
    assert max_response.json() == {"reply": f"Received: {max_message}"}


def test_dry_run_message_rejects_empty_message() -> None:
    response = client.post("/api/dry-run/message", json={"message": ""})

    assert response.status_code == 422


def test_dry_run_message_rejects_overlong_message() -> None:
    response = client.post("/api/dry-run/message", json={"message": "a" * 501})

    assert response.status_code == 422


def test_dry_run_message_rejects_missing_message() -> None:
    response = client.post("/api/dry-run/message", json={})

    assert response.status_code == 422


def test_cors_allows_local_frontend_origin() -> None:
    response = client.options(
        "/api/dry-run/message",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
