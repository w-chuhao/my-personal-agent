import secrets
import time
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated, Protocol, cast

import httpx
from fastapi import Depends
from firebase_admin import firestore
from google.api_core.exceptions import AlreadyExists
from google.cloud.firestore_v1 import Client as FirestoreClient
from google.cloud.firestore_v1 import Transaction as FirestoreTransaction
from google.cloud.firestore_v1 import transactional

from app.auth import ensure_firebase_app
from app.config import Settings, get_settings
from app.schemas import TelegramLinkTokenResponse, TelegramUpdate, TelegramWebhookResponse
from app.services.finance_service import to_utc_iso
from app.services.gemini_service import ChatService, get_chat_service


class TelegramStore(Protocol):
    """Persistence boundary for Telegram linking tokens, chat bindings, and update deduplication."""

    def create_link_token(self, uid: str, token: str, expires_at: str) -> None:
        """Persist a short-lived, single-use linking token."""
        ...

    def consume_link_token(self, token: str, now_iso: str) -> str | None:
        """Atomically validate and consume a linking token, returning uid if valid."""
        ...

    def bind_telegram_chat(self, uid: str, chat_id: int, telegram_user_id: int | None) -> None:
        """Bind a Telegram chat_id to an owner uid."""
        ...

    def get_uid_by_chat_id(self, chat_id: int) -> str | None:
        """Resolve a linked Telegram chat_id to an owner uid, or None if unlinked."""
        ...

    def claim_update_id(self, update_id: int) -> bool:
        """Claim an inbound Telegram update_id; return False if already processed."""
        ...


class TelegramMessenger(Protocol):
    """Outbound Telegram Bot API messaging boundary."""

    def send_message(self, chat_id: int, text: str) -> None:
        """Send a text reply to a Telegram chat."""
        ...


class HttpxTelegramMessenger:
    """HTTPX implementation of TelegramMessenger."""

    def __init__(self, bot_token: str | None) -> None:
        self._bot_token = (bot_token or "").strip()

    def send_message(self, chat_id: int, text: str) -> None:
        if not self._bot_token:
            return
        url = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
        try:
            httpx.post(url, json={"chat_id": chat_id, "text": text}, timeout=5.0)
        except httpx.HTTPError:
            return


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by Telegram chat ID."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: int,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock if clock is not None else time.monotonic
        self._events: dict[int, deque[float]] = {}

    def allow(self, key: int) -> bool:
        """Return True if request is within rate limit, else False."""
        now = self._clock()
        cutoff = now - self._window_seconds
        bucket = self._events.setdefault(key, deque())
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self._max_requests:
            return False
        bucket.append(now)
        return True


class FirestoreTelegramStore:
    """Firestore implementation of TelegramStore."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: FirestoreClient | None = None

    def _get_client(self) -> FirestoreClient:
        if self._client is None:
            app = ensure_firebase_app(self._settings)
            self._client = cast(FirestoreClient, firestore.client(app=app))
        return self._client

    def create_link_token(self, uid: str, token: str, expires_at: str) -> None:
        self._get_client().collection("telegram_link_tokens").document(token).set(
            {
                "uid": uid,
                "expires_at": expires_at,
                "used": False,
            }
        )

    def consume_link_token(self, token: str, now_iso: str) -> str | None:
        client = self._get_client()
        doc_ref = client.collection("telegram_link_tokens").document(token)
        transaction = client.transaction()

        @transactional
        def _consume(tx: FirestoreTransaction) -> str | None:
            snapshot = doc_ref.get(transaction=tx)
            if not snapshot.exists:
                return None
            payload = snapshot.to_dict() or {}
            if payload.get("used") is True:
                return None
            expires_at = str(payload.get("expires_at", ""))
            if not expires_at or expires_at <= now_iso:
                return None
            uid_raw = payload.get("uid")
            if not isinstance(uid_raw, str) or not uid_raw.strip():
                return None
            tx.update(doc_ref, {"used": True, "used_at": now_iso})
            return uid_raw.strip()

        return cast(str | None, _consume(transaction))

    def bind_telegram_chat(self, uid: str, chat_id: int, telegram_user_id: int | None) -> None:
        client = self._get_client()
        linked_at = to_utc_iso()
        client.collection("users").document(uid).collection("integrations").document("telegram").set(
            {
                "telegram_chat_id": chat_id,
                "telegram_user_id": telegram_user_id,
                "linked_at": linked_at,
            }
        )
        client.collection("telegram_chat_links").document(str(chat_id)).set(
            {
                "uid": uid,
                "telegram_user_id": telegram_user_id,
                "linked_at": linked_at,
            }
        )

    def get_uid_by_chat_id(self, chat_id: int) -> str | None:
        snapshot = (
            self._get_client().collection("telegram_chat_links").document(str(chat_id)).get()
        )
        if not snapshot.exists:
            return None
        payload = snapshot.to_dict() or {}
        uid_raw = payload.get("uid")
        if isinstance(uid_raw, str) and uid_raw.strip():
            return uid_raw.strip()
        return None

    def claim_update_id(self, update_id: int) -> bool:
        doc_ref = self._get_client().collection("telegram_updates").document(str(update_id))
        try:
            doc_ref.create({"claimed_at": to_utc_iso()})
            return True
        except AlreadyExists:
            return False


class TelegramService:
    """Orchestrates Telegram account linking and webhook message processing."""

    def __init__(
        self,
        store: TelegramStore,
        chat_service: ChatService,
        messenger: TelegramMessenger,
        settings: Settings,
        rate_limiter: SlidingWindowRateLimiter | None = None,
        now_fn: Callable[[], datetime] | None = None,
    ) -> None:
        self._store = store
        self._chat_service = chat_service
        self._messenger = messenger
        self._settings = settings
        self._rate_limiter = (
            rate_limiter
            if rate_limiter is not None
            else SlidingWindowRateLimiter(
                max_requests=settings.telegram_rate_limit_max_requests,
                window_seconds=settings.telegram_rate_limit_window_seconds,
            )
        )
        self._now_fn = now_fn if now_fn is not None else lambda: datetime.now(UTC)

    def generate_link_token(self, uid: str) -> TelegramLinkTokenResponse:
        """Create a short-lived, single-use linking token bound to the owner uid."""
        token = secrets.token_urlsafe(24)
        ttl_seconds = self._settings.telegram_link_token_ttl_seconds
        expires_dt = self._now_fn() + timedelta(seconds=ttl_seconds)
        expires_at = to_utc_iso(expires_dt)
        self._store.create_link_token(uid=uid, token=token, expires_at=expires_at)
        return TelegramLinkTokenResponse(token=token, expires_at=expires_at)

    def handle_webhook(self, update: TelegramUpdate) -> TelegramWebhookResponse:
        """Process an inbound Telegram update with deduplication, auth, and rate limiting."""
        if not self._store.claim_update_id(update.update_id):
            return TelegramWebhookResponse(status="duplicate")

        message = update.message
        if message is None or message.text is None or not message.text.strip():
            return TelegramWebhookResponse(status="ignored")

        chat_id = message.chat.id
        from_user_id = message.from_user.id if message.from_user is not None else None
        text = message.text.strip()

        allowed_tg_uid = self._settings.allowed_telegram_user_id
        if allowed_tg_uid is not None and from_user_id != allowed_tg_uid:
            reply = "Unauthorized Telegram user."
            self._messenger.send_message(chat_id, reply)
            return TelegramWebhookResponse(status="rejected", reply=reply)

        if not self._rate_limiter.allow(chat_id):
            reply = "Too many requests. Please wait a moment before sending another message."
            self._messenger.send_message(chat_id, reply)
            return TelegramWebhookResponse(status="rate_limited", reply=reply)

        if text.startswith("/link"):
            parts = text.split(maxsplit=1)
            if len(parts) < 2 or not parts[1].strip():
                reply = "Usage: /link <token>"
                self._messenger.send_message(chat_id, reply)
                return TelegramWebhookResponse(status="rejected", reply=reply)

            token = parts[1].strip()
            now_iso = to_utc_iso(self._now_fn())
            uid = self._store.consume_link_token(token, now_iso)
            if uid is None:
                reply = (
                    "Invalid or expired link token. "
                    "Please generate a new token from the Lumi dashboard."
                )
                self._messenger.send_message(chat_id, reply)
                return TelegramWebhookResponse(status="rejected", reply=reply)

            self._store.bind_telegram_chat(uid=uid, chat_id=chat_id, telegram_user_id=from_user_id)
            reply = (
                "Telegram account linked to Lumi! "
                "Send an expense like 'lunch $12.50' to log it."
            )
            self._messenger.send_message(chat_id, reply)
            return TelegramWebhookResponse(status="linked", reply=reply)

        uid = self._store.get_uid_by_chat_id(chat_id)
        if uid is None:
            reply = (
                "This Telegram chat is not linked to Lumi. "
                "Generate a link token in the web dashboard and send /link <token>."
            )
            self._messenger.send_message(chat_id, reply)
            return TelegramWebhookResponse(status="rejected", reply=reply)

        chat_response = self._chat_service.process_message(uid, text, source="telegram")
        self._messenger.send_message(chat_id, chat_response.reply)
        return TelegramWebhookResponse(status="processed", reply=chat_response.reply)


_default_rate_limiter: SlidingWindowRateLimiter | None = None


def get_telegram_store(
    settings: Annotated[Settings, Depends(get_settings)],
) -> TelegramStore:
    """Provide the configured TelegramStore instance."""
    return FirestoreTelegramStore(settings)


def get_telegram_messenger(
    settings: Annotated[Settings, Depends(get_settings)],
) -> TelegramMessenger:
    """Provide the configured TelegramMessenger instance."""
    return HttpxTelegramMessenger(settings.telegram_bot_token)


def get_telegram_service(
    store: Annotated[TelegramStore, Depends(get_telegram_store)],
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
    messenger: Annotated[TelegramMessenger, Depends(get_telegram_messenger)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TelegramService:
    """Provide the configured TelegramService instance with shared rate limiter."""
    global _default_rate_limiter
    if _default_rate_limiter is None:
        _default_rate_limiter = SlidingWindowRateLimiter(
            max_requests=settings.telegram_rate_limit_max_requests,
            window_seconds=settings.telegram_rate_limit_window_seconds,
        )
    return TelegramService(
        store=store,
        chat_service=chat_service,
        messenger=messenger,
        settings=settings,
        rate_limiter=_default_rate_limiter,
    )
