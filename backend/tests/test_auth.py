import json
from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.auth import FirebaseAdminTokenVerifier, TokenVerificationError, get_token_verifier
from app.config import Settings, get_settings
from app.main import app


class StubTokenVerifier:
    """In-memory TokenVerifier stub for auth dependency tests."""

    def __init__(
        self,
        claims: dict[str, object] | None = None,
        error: Exception | None = None,
    ) -> None:
        self._claims = claims or {}
        self._error = error

    def verify_id_token(self, id_token: str) -> dict[str, object]:
        if self._error is not None:
            raise self._error
        return self._claims


@pytest.fixture(autouse=True)
def clear_dependency_overrides() -> Generator[None, None, None]:
    """Ensure FastAPI dependency overrides are reset after every test."""
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


def test_missing_authorization_header_returns_401() -> None:
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Missing authentication token"}


def test_non_bearer_scheme_returns_401() -> None:
    response = client.get("/api/auth/me", headers={"Authorization": "Basic dXNlcjpwYXNz"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Missing authentication token"}


def test_invalid_or_expired_token_returns_401() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        allowed_owner_email="owner@example.com",
    )
    app.dependency_overrides[get_token_verifier] = lambda: StubTokenVerifier(
        error=TokenVerificationError("Token expired"),
    )

    response = client.get("/api/auth/me", headers={"Authorization": "Bearer expired-token"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or expired authentication token"}


def test_unverified_email_returns_403() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        allowed_owner_email="owner@example.com",
    )
    app.dependency_overrides[get_token_verifier] = lambda: StubTokenVerifier(
        claims={
            "uid": "owner-uid-123",
            "email": "owner@example.com",
            "email_verified": False,
        },
    )

    response = client.get("/api/auth/me", headers={"Authorization": "Bearer valid-token"})

    assert response.status_code == 403
    assert response.json() == {"detail": "Email address must be verified"}


def test_non_owner_email_returns_403() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        allowed_owner_email="owner@example.com",
    )
    app.dependency_overrides[get_token_verifier] = lambda: StubTokenVerifier(
        claims={
            "uid": "other-uid-456",
            "email": "intruder@example.com",
            "email_verified": True,
        },
    )

    response = client.get("/api/auth/me", headers={"Authorization": "Bearer valid-token"})

    assert response.status_code == 403
    assert response.json() == {"detail": "Authenticated user is not the allowed owner"}


def test_non_owner_uid_returns_403() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        allowed_owner_email="owner@example.com",
        allowed_owner_uid="expected-uid",
    )
    app.dependency_overrides[get_token_verifier] = lambda: StubTokenVerifier(
        claims={
            "uid": "different-uid",
            "email": "owner@example.com",
            "email_verified": True,
        },
    )

    response = client.get("/api/auth/me", headers={"Authorization": "Bearer valid-token"})

    assert response.status_code == 403
    assert response.json() == {"detail": "Authenticated user is not the allowed owner"}


def test_unconfigured_allowlist_fails_closed_with_403() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        allowed_owner_email=None,
        allowed_owner_uid=None,
    )
    app.dependency_overrides[get_token_verifier] = lambda: StubTokenVerifier(
        claims={
            "uid": "owner-uid-123",
            "email": "owner@example.com",
            "email_verified": True,
        },
    )

    response = client.get("/api/auth/me", headers={"Authorization": "Bearer valid-token"})

    assert response.status_code == 403
    assert response.json() == {"detail": "Owner allowlist is not configured"}


def test_valid_owner_token_returns_200_with_server_derived_uid() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        allowed_owner_email="Owner@Example.com",
    )
    app.dependency_overrides[get_token_verifier] = lambda: StubTokenVerifier(
        claims={
            "uid": "server-verified-uid",
            "email": "owner@example.com",
            "email_verified": True,
        },
    )

    response = client.get(
        "/api/auth/me?uid=spoofed-client-uid",
        headers={"Authorization": "Bearer valid-owner-token"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "uid": "server-verified-uid",
        "email": "owner@example.com",
    }


def test_public_endpoints_remain_accessible_without_token() -> None:
    health = client.get("/api/health")
    dry_run = client.post("/api/dry-run/message", json={"message": "hello"})

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert dry_run.status_code == 200
    assert dry_run.json() == {"reply": "Received: hello"}


def test_firebase_verifier_supports_inline_service_account_json() -> None:
    fake_sa = {"type": "service_account", "project_id": "demo-project"}
    settings = Settings(firebase_service_account_json=json.dumps(fake_sa))
    verifier = FirebaseAdminTokenVerifier(settings)
    fake_app = MagicMock()

    with (
        patch("app.auth.firebase_admin.get_app", side_effect=ValueError("not initialized")),
        patch("app.auth.credentials.Certificate", return_value="cert-obj") as mock_cert,
        patch("app.auth.firebase_admin.initialize_app", return_value=fake_app) as mock_init,
        patch(
            "app.auth.firebase_auth.verify_id_token",
            return_value={"uid": "u1", "email": "a@b.com", "email_verified": True},
        ) as mock_verify,
    ):
        claims = verifier.verify_id_token("raw-jwt")

    mock_cert.assert_called_once_with(fake_sa)
    mock_init.assert_called_once_with("cert-obj")
    mock_verify.assert_called_once_with("raw-jwt", app=fake_app, check_revoked=False)
    assert claims["uid"] == "u1"


def test_firebase_verifier_supports_google_application_credentials_path() -> None:
    settings = Settings(google_application_credentials="/tmp/service-account.json")
    verifier = FirebaseAdminTokenVerifier(settings)
    fake_app = MagicMock()

    with (
        patch("app.auth.firebase_admin.get_app", side_effect=ValueError("not initialized")),
        patch("app.auth.credentials.Certificate", return_value="path-cert") as mock_cert,
        patch("app.auth.firebase_admin.initialize_app", return_value=fake_app) as mock_init,
        patch(
            "app.auth.firebase_auth.verify_id_token",
            return_value={"uid": "u2", "email": "a@b.com", "email_verified": True},
        ),
    ):
        claims = verifier.verify_id_token("raw-jwt")

    mock_cert.assert_called_once_with("/tmp/service-account.json")
    mock_init.assert_called_once_with("path-cert")
    assert claims["uid"] == "u2"


def test_firebase_verifier_rejects_invalid_inline_json() -> None:
    settings = Settings(firebase_service_account_json="{not-valid-json")
    verifier = FirebaseAdminTokenVerifier(settings)

    with (
        patch("app.auth.firebase_admin.get_app", side_effect=ValueError("not initialized")),
        pytest.raises(TokenVerificationError),
    ):
        verifier.verify_id_token("raw-jwt")
