from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
from google.genai import types

from app.auth import AuthenticatedOwner, get_current_owner
from app.config import Settings, get_settings
from app.main import app
from app.services.gemini_service import GeminiChatService
from app.services.telegram_service import (
    SlidingWindowRateLimiter,
    TelegramService,
    get_telegram_service,
)
from tests.test_api_finance import FakeFinanceStore


class FakeTelegramStore:
    """In-memory TelegramStore for isolated unit and webhook integration tests."""

    def __init__(self) -> None:
        self.tokens: dict[str, dict[str, object]] = {}
        self.chat_to_uid: dict[int, str] = {}
        self.user_integrations: dict[str, dict[str, object]] = {}
        self.claimed_updates: set[int] = set()

    def create_link_token(self, uid: str, token: str, expires_at: str) -> None:
        self.tokens[token] = {"uid": uid, "expires_at": expires_at, "used": False}

    def consume_link_token(self, token: str, now_iso: str) -> str | None:
        record = self.tokens.get(token)
        if record is None or record.get("used") is True:
            return None
        expires_at = str(record.get("expires_at", ""))
        if not expires_at or expires_at <= now_iso:
            return None
        record["used"] = True
        return str(record["uid"])

    def bind_telegram_chat(self, uid: str, chat_id: int, telegram_user_id: int | None) -> None:
        self.chat_to_uid[chat_id] = uid
        self.user_integrations[uid] = {
            "telegram_chat_id": chat_id,
            "telegram_user_id": telegram_user_id,
        }

    def get_uid_by_chat_id(self, chat_id: int) -> str | None:
        return self.chat_to_uid.get(chat_id)

    def claim_update_id(self, update_id: int) -> bool:
        if update_id in self.claimed_updates:
            return False
        self.claimed_updates.add(update_id)
        return True


class RecordingMessenger:
    """Records outbound Telegram messages in memory."""

    def __init__(self) -> None:
        self.sent: list[tuple[int, str]] = []

    def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append((chat_id, text))


@pytest.fixture(autouse=True)
def reset_overrides() -> Generator[None, None, None]:
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


def _setup_telegram_env(
    *,
    secret: str = "tg-secret-123",
    allowed_tg_user_id: int | None = None,
    max_requests: int = 20,
    now_ref: list[datetime] | None = None,
) -> tuple[FakeTelegramStore, FakeFinanceStore, RecordingMessenger, MagicMock]:
    tg_store = FakeTelegramStore()
    finance_store = FakeFinanceStore()
    messenger = RecordingMessenger()
    mock_genai = MagicMock()
    settings = Settings(
        telegram_webhook_secret=secret,
        allowed_telegram_user_id=allowed_tg_user_id,
        gemini_api_key="test-key",
        gemini_model="gemini-3.5-flash-lite",
        telegram_rate_limit_max_requests=max_requests,
        telegram_rate_limit_window_seconds=60,
    )
    chat_service = GeminiChatService(store=finance_store, settings=settings, client=mock_genai)
    clock_now = now_ref if now_ref is not None else [datetime(2026, 12, 25, 12, 0, 0, tzinfo=UTC)]
    service = TelegramService(
        store=tg_store,
        chat_service=chat_service,
        messenger=messenger,
        settings=settings,
        rate_limiter=SlidingWindowRateLimiter(max_requests=max_requests, window_seconds=60),
        now_fn=lambda: clock_now[0],
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_telegram_service] = lambda: service
    app.dependency_overrides[get_current_owner] = lambda: AuthenticatedOwner(
        uid="owner-uid",
        email="owner@example.com",
        email_verified=True,
    )
    return tg_store, finance_store, messenger, mock_genai


def test_link_token_requires_authentication() -> None:
    response = client.post("/api/telegram/link-token")
    assert response.status_code == 401


def test_webhook_rejects_missing_or_invalid_secret_with_403() -> None:
    _setup_telegram_env(secret="expected-secret")

    missing = client.post("/api/telegram/webhook", json={"update_id": 1})
    invalid = client.post(
        "/api/telegram/webhook",
        json={"update_id": 2},
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
    )

    assert missing.status_code == 403
    assert invalid.status_code == 403


def test_webhook_rejects_unlinked_chat_without_calling_gemini() -> None:
    _, finance_store, messenger, mock_genai = _setup_telegram_env()

    response = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 100,
            "message": {
                "message_id": 1,
                "chat": {"id": 99999, "type": "private"},
                "from": {"id": 99999, "username": "stranger"},
                "text": "spent $12.50 on lunch",
            },
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    mock_genai.models.generate_content.assert_not_called()
    assert finance_store.list_transactions("owner-uid") == []
    assert len(messenger.sent) == 1


def test_webhook_rejects_unauthorized_telegram_user_without_calling_gemini() -> None:
    tg_store, _, _, mock_genai = _setup_telegram_env(allowed_tg_user_id=11111)
    tg_store.bind_telegram_chat(uid="owner-uid", chat_id=22222, telegram_user_id=22222)

    response = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 101,
            "message": {
                "message_id": 2,
                "chat": {"id": 22222, "type": "private"},
                "from": {"id": 22222, "username": "other"},
                "text": "spent $5 on coffee",
            },
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    mock_genai.models.generate_content.assert_not_called()


def test_link_token_expiry_and_single_use_enforcement() -> None:
    now_ref = [datetime(2026, 12, 25, 12, 0, 0, tzinfo=UTC)]
    tg_store, _, _, _ = _setup_telegram_env(now_ref=now_ref)

    token_resp = client.post("/api/telegram/link-token")
    assert token_resp.status_code == 200
    token = token_resp.json()["token"]

    # Advance past 10-minute TTL -> expired
    now_ref[0] = now_ref[0] + timedelta(minutes=11)
    expired_resp = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 200,
            "message": {
                "chat": {"id": 55555},
                "from": {"id": 55555},
                "text": f"/link {token}",
            },
        },
    )
    assert expired_resp.status_code == 200
    assert expired_resp.json()["status"] == "rejected"
    assert tg_store.get_uid_by_chat_id(55555) is None

    # Issue fresh token, link once, then attempt reuse
    fresh_token = client.post("/api/telegram/link-token").json()["token"]
    first_link = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 201,
            "message": {
                "chat": {"id": 55555},
                "from": {"id": 55555},
                "text": f"/link {fresh_token}",
            },
        },
    )
    assert first_link.status_code == 200
    assert first_link.json()["status"] == "linked"
    assert tg_store.get_uid_by_chat_id(55555) == "owner-uid"

    reuse_link = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 202,
            "message": {
                "chat": {"id": 66666},
                "from": {"id": 66666},
                "text": f"/link {fresh_token}",
            },
        },
    )
    assert reuse_link.status_code == 200
    assert reuse_link.json()["status"] == "rejected"
    assert tg_store.get_uid_by_chat_id(66666) is None


def test_duplicate_update_id_is_idempotent_and_linked_expense_logs_end_to_end() -> None:
    _, finance_store, messenger, mock_genai = _setup_telegram_env(allowed_tg_user_id=77777)

    def fake_generate_content(
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> SimpleNamespace:
        assert config.tools is not None
        log_expense_fn = config.tools[0]
        assert callable(log_expense_fn)
        log_expense_fn(1250, "Food", "Lunch")
        return SimpleNamespace(text="Logged S$12.50 for Lunch under Food.")

    mock_genai.models.generate_content.side_effect = fake_generate_content

    token = client.post("/api/telegram/link-token").json()["token"]
    link_resp = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 300,
            "message": {
                "chat": {"id": 77777},
                "from": {"id": 77777},
                "text": f"/link {token}",
            },
        },
    )
    assert link_resp.json()["status"] == "linked"

    expense_payload = {
        "update_id": 301,
        "message": {
            "chat": {"id": 77777},
            "from": {"id": 77777},
            "text": "spent $12.50 on lunch",
        },
    }
    first = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json=expense_payload,
    )
    duplicate = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json=expense_payload,
    )

    assert first.status_code == 200
    assert first.json()["status"] == "processed"
    assert duplicate.status_code == 200
    assert duplicate.json()["status"] == "duplicate"
    assert mock_genai.models.generate_content.call_count == 1

    txs = finance_store.list_transactions("owner-uid")
    assert len(txs) == 1
    assert txs[0].amount_cents == 1250
    assert txs[0].source == "telegram"
    assert messenger.sent[-1] == (77777, "Logged S$12.50 for Lunch under Food.")


def test_webhook_rate_limiting_and_gemini_429_fallback() -> None:
    tg_store, _, _, mock_genai = _setup_telegram_env(max_requests=1)
    tg_store.bind_telegram_chat(uid="owner-uid", chat_id=88888, telegram_user_id=88888)
    mock_genai.models.generate_content.side_effect = genai_errors.APIError(
        429,
        {"error": {"message": "Quota exceeded"}},
    )

    first = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 401,
            "message": {"chat": {"id": 88888}, "from": {"id": 88888}, "text": "coffee $4"},
        },
    )
    second = client.post(
        "/api/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "tg-secret-123"},
        json={
            "update_id": 402,
            "message": {"chat": {"id": 88888}, "from": {"id": 88888}, "text": "tea $3"},
        },
    )

    assert first.status_code == 200
    assert first.json()["status"] == "processed"
    assert "rate limits" in (first.json()["reply"] or "").lower()
    assert second.status_code == 200
    assert second.json()["status"] == "rate_limited"
    assert mock_genai.models.generate_content.call_count == 1
