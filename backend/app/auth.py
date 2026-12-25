import json
from typing import Annotated, Protocol

import firebase_admin
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials
from firebase_admin.exceptions import FirebaseError
from pydantic import BaseModel

from app.config import Settings, get_settings

_bearer_scheme = HTTPBearer(auto_error=False)


class TokenVerificationError(Exception):
    """Raised when a Firebase ID token cannot be verified."""


class AuthenticatedOwner(BaseModel):
    """Verified owner identity derived exclusively from a server-verified ID token."""

    uid: str
    email: str
    email_verified: bool


class TokenVerifier(Protocol):
    """Service boundary for verifying Firebase ID tokens."""

    def verify_id_token(self, id_token: str) -> dict[str, object]:
        """Verify an ID token and return its decoded claims."""
        ...


def ensure_firebase_app(settings: Settings) -> firebase_admin.App:
    """Return the initialized Firebase Admin app, initializing from settings if needed."""
    try:
        return firebase_admin.get_app()
    except ValueError:
        pass

    try:
        raw_json = (settings.firebase_service_account_json or "").strip()
        creds_path = (settings.google_application_credentials or "").strip()

        if raw_json:
            service_account_info: object = json.loads(raw_json)
            if not isinstance(service_account_info, dict):
                raise TokenVerificationError("Invalid Firebase service account configuration")
            cred = credentials.Certificate(service_account_info)
            return firebase_admin.initialize_app(cred)
        if creds_path:
            cred = credentials.Certificate(creds_path)
            return firebase_admin.initialize_app(cred)
        return firebase_admin.initialize_app()
    except TokenVerificationError:
        raise
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        raise TokenVerificationError("Firebase Admin initialization failed") from exc


class FirebaseAdminTokenVerifier:
    """Firebase Admin SDK implementation of TokenVerifier."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._app: firebase_admin.App | None = None

    def _get_or_init_app(self) -> firebase_admin.App:
        if self._app is None:
            self._app = ensure_firebase_app(self._settings)
        return self._app

    def verify_id_token(self, id_token: str) -> dict[str, object]:
        """Verify a Firebase ID token via Firebase Admin SDK."""
        app = self._get_or_init_app()
        try:
            decoded: dict[str, object] = firebase_auth.verify_id_token(
                id_token,
                app=app,
                check_revoked=False,
            )
        except (
            firebase_auth.InvalidIdTokenError,
            firebase_auth.CertificateFetchError,
            FirebaseError,
            ValueError,
        ) as exc:
            raise TokenVerificationError("Invalid or expired authentication token") from exc

        return decoded


def get_token_verifier(
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenVerifier:
    """Provide the configured TokenVerifier instance."""
    return FirebaseAdminTokenVerifier(settings)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=detail,
    )


def get_current_owner(
    credentials_header: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
    verifier: Annotated[TokenVerifier, Depends(get_token_verifier)],
) -> AuthenticatedOwner:
    """Validate the Bearer Firebase ID token and enforce the owner allowlist."""
    if (
        credentials_header is None
        or credentials_header.scheme.lower() != "bearer"
        or not credentials_header.credentials.strip()
    ):
        raise _unauthorized("Missing authentication token")

    try:
        claims = verifier.verify_id_token(credentials_header.credentials.strip())
    except TokenVerificationError as exc:
        raise _unauthorized("Invalid or expired authentication token") from exc

    uid_raw = claims.get("uid")
    if not isinstance(uid_raw, str) or not uid_raw.strip():
        raise _unauthorized("Invalid authentication token")
    uid = uid_raw.strip()

    if claims.get("email_verified") is not True:
        raise _forbidden("Email address must be verified")

    email_raw = claims.get("email")
    email = email_raw.strip() if isinstance(email_raw, str) else ""

    allowed_email = (settings.allowed_owner_email or "").strip().lower()
    allowed_uid = (settings.allowed_owner_uid or "").strip()

    if not allowed_email and not allowed_uid:
        raise _forbidden("Owner allowlist is not configured")

    if allowed_email and email.lower() != allowed_email:
        raise _forbidden("Authenticated user is not the allowed owner")

    if allowed_uid and uid != allowed_uid:
        raise _forbidden("Authenticated user is not the allowed owner")

    return AuthenticatedOwner(uid=uid, email=email, email_verified=True)
