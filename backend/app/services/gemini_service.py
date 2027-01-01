import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Protocol, cast

from fastapi import Depends
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.config import Settings, get_settings
from app.schemas import (
    CATEGORIES,
    Category,
    ChatResponse,
    Transaction,
    TransactionCreate,
    TransactionSource,
)
from app.services.finance_service import (
    SINGAPORE_TZ,
    calculate_category_breakdown,
    current_singapore_month,
    get_singapore_month,
)
from app.services.firestore_service import FinanceStore, get_finance_store

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_CARD_OR_ACCOUNT_RE = re.compile(r"\b(?:\d{4}[-\s]?){3,4}\d{1,4}\b|\b\d{9,}\b")
_PHONE_RE = re.compile(
    r"(?<!\S)(?:\+\d{1,3}[-\s]?)?(?:\(\d{2,4}\)[-\s]?|\d{3,4}[-\s])\d{4}(?:[-\s]?\d{4})?\b"
)
_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

FALLBACK_REPLY = (
    "Lumi AI is temporarily unavailable due to rate limits or missing API configuration. "
    "Your dashboard and manual transaction logging remain fully available."
)

SYSTEM_INSTRUCTION = (
    "You are Lumi, a concise personal finance assistant. "
    "The default currency is SGD (displayed as S$) and amounts are stored in integer cents "
    "(e.g. S$12.50 = 1250 cents). "
    "When the user describes an expense, call log_expense immediately without asking for "
    "confirmation. "
    "When the user asks to set or update their monthly budget, call set_monthly_budget. "
    "When the user asks for a monthly spending breakdown by category, call "
    "get_monthly_spending_by_category and reply in concise plain text (no charts or images). "
    "Valid categories are: Food, Groceries, Transport, Shopping, Bills, Entertainment, Other. "
    "After logging an expense, reply concisely with what was logged and the current monthly "
    "spending vs budget."
)


def strip_pii(text: str) -> str:
    """Redact emails, phone numbers, and account/card numbers before sending text to Gemini."""
    cleaned = _EMAIL_RE.sub("[EMAIL]", text)
    cleaned = _CARD_OR_ACCOUNT_RE.sub("[ACCOUNT]", cleaned)
    cleaned = _PHONE_RE.sub("[PHONE]", cleaned)
    return cleaned


def _normalize_category(raw_category: str) -> Category:
    lowered = raw_category.strip().lower()
    for category in CATEGORIES:
        if category.lower() == lowered:
            return category
    return "Other"


def _parse_singapore_date_to_utc(raw_date: str) -> datetime | None:
    cleaned = raw_date.strip()
    if not _DATE_RE.match(cleaned):
        return None
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError:
        return None
    # Anchor to 12:00 Asia/Singapore so UTC conversion keeps the expected calendar date.
    sg_noon = datetime(parsed.year, parsed.month, parsed.day, 12, 0, 0, tzinfo=SINGAPORE_TZ)
    return sg_noon.astimezone(UTC)


def _resolve_target_month(raw_month: str | None, now_utc: datetime) -> str | None:
    if raw_month is None or not raw_month.strip():
        return current_singapore_month(now_utc)
    cleaned = raw_month.strip()
    if not _MONTH_RE.match(cleaned):
        return None
    month_num = int(cleaned[5:7])
    if month_num < 1 or month_num > 12:
        return None
    return cleaned


def _build_system_instruction(now_utc: datetime) -> str:
    sg_now = now_utc.astimezone(SINGAPORE_TZ)
    sg_date = sg_now.strftime("%Y-%m-%d")
    sg_month = sg_now.strftime("%Y-%m")
    return (
        f"{SYSTEM_INSTRUCTION} "
        f"Current Asia/Singapore date is {sg_date} (current month {sg_month}). "
        f"If the user mentions a relative or partial date (e.g. 'yesterday' or 'Dec 12'), "
        f"resolve it relative to {sg_date} in Asia/Singapore time and pass date='YYYY-MM-DD' "
        "to log_expense. If no date is mentioned, omit date."
    )


class ChatService(Protocol):
    """Service boundary for natural-language finance chat."""

    def process_message(
        self,
        uid: str,
        message: str,
        source: TransactionSource = "web_chat",
    ) -> ChatResponse:
        """Process a user chat message and return reply + logged transactions."""
        ...


class GeminiChatService:
    """google-genai implementation of ChatService with tool calling and 429 fallback."""

    def __init__(
        self,
        store: FinanceStore,
        settings: Settings,
        client: genai.Client | None = None,
        now_fn: Callable[[], datetime] | None = None,
    ) -> None:
        self._store = store
        self._settings = settings
        self._client = client
        self._now_fn: Callable[[], datetime] = now_fn or (lambda: datetime.now(UTC))

    def _get_client(self) -> genai.Client | None:
        if self._client is not None:
            return self._client
        api_key = (self._settings.gemini_api_key or "").strip()
        if not api_key:
            return None
        self._client = genai.Client(api_key=api_key)
        return self._client

    def process_message(
        self,
        uid: str,
        message: str,
        source: TransactionSource = "web_chat",
    ) -> ChatResponse:
        """Sanitize input, invoke Gemini with finance tools, and handle quota fallbacks."""
        client = self._get_client()
        if client is None:
            return ChatResponse(
                reply=FALLBACK_REPLY,
                logged_transactions=[],
                ai_fallback=True,
            )

        raw_now = self._now_fn()
        now_utc = raw_now.replace(tzinfo=UTC) if raw_now.tzinfo is None else raw_now.astimezone(UTC)
        sanitized_message = strip_pii(message)
        logged_transactions: list[Transaction] = []

        def log_expense(
            amount_cents: int,
            category: str,
            description: str,
            date: str | None = None,
        ) -> dict[str, object]:
            """Log a single expense immediately in integer cents.

            Args:
                amount_cents: Positive expense amount in integer cents (e.g. 1250 for S$12.50).
                category: One of Food, Groceries, Transport, Shopping, Bills, Entertainment, Other.
                description: Short merchant or expense note (1-200 chars).
                date: Optional YYYY-MM-DD date in Asia/Singapore time; defaults to today.
            """
            if amount_cents < 1:
                return {"error": "amount_cents must be at least 1"}

            occurred_dt = now_utc
            if date is not None and date.strip():
                parsed_dt = _parse_singapore_date_to_utc(date)
                if parsed_dt is None:
                    return {"error": "date must be a valid YYYY-MM-DD date"}
                occurred_dt = parsed_dt

            resolved_category = _normalize_category(category)
            trimmed_desc = description.strip()[:200] or "Expense"
            tx = self._store.create_transaction(
                uid,
                TransactionCreate(
                    amount_cents=amount_cents,
                    currency="SGD",
                    category=resolved_category,
                    description=trimmed_desc,
                    occurred_at=occurred_dt,
                ),
                source=source,
            )
            logged_transactions.append(tx)

            month = get_singapore_month(tx.occurred_at)
            month_txs = [
                item
                for item in self._store.list_transactions(uid)
                if get_singapore_month(item.occurred_at) == month
            ]
            monthly_total_cents = sum(item.amount_cents for item in month_txs)
            budget = self._store.get_budget(uid, month)

            return {
                "transaction_id": tx.id,
                "amount_cents": tx.amount_cents,
                "category": tx.category,
                "description": tx.description,
                "occurred_at": tx.occurred_at,
                "month": month,
                "monthly_total_cents": monthly_total_cents,
                "monthly_budget_cents": budget.budget_cents if budget is not None else None,
            }

        def set_monthly_budget(budget_cents: int, month: str | None = None) -> dict[str, object]:
            """Set or update the overall monthly budget in integer cents.

            Args:
                budget_cents: Non-negative overall monthly budget in integer cents.
                month: Optional YYYY-MM month; defaults to current Asia/Singapore month.
            """
            if budget_cents < 0:
                return {"error": "budget_cents must be non-negative"}

            target_month = _resolve_target_month(month, now_utc)
            if target_month is None:
                return {"error": "month must be a valid YYYY-MM month"}

            budget = self._store.upsert_budget(uid, target_month, budget_cents)
            return {
                "month": budget.month,
                "budget_cents": budget.budget_cents,
                "currency": budget.currency,
            }

        def get_monthly_spending_by_category(month: str | None = None) -> dict[str, object]:
            """Get spending totals by category, overall total, and monthly budget in cents.

            Args:
                month: Optional YYYY-MM month; defaults to current Asia/Singapore month.
            """
            target_month = _resolve_target_month(month, now_utc)
            if target_month is None:
                return {"error": "month must be a valid YYYY-MM month"}

            month_txs = [
                item
                for item in self._store.list_transactions(uid)
                if get_singapore_month(item.occurred_at) == target_month
            ]
            category_totals = calculate_category_breakdown(month_txs)
            total_cents = sum(item.total_cents for item in category_totals)
            budget = self._store.get_budget(uid, target_month)

            return {
                "month": target_month,
                "currency": "SGD",
                "total_cents": total_cents,
                "monthly_budget_cents": budget.budget_cents if budget is not None else None,
                "by_category": {item.category: item.total_cents for item in category_totals},
            }

        try:
            response = client.models.generate_content(
                model=self._settings.gemini_model,
                contents=sanitized_message,
                config=types.GenerateContentConfig(
                    tools=[log_expense, set_monthly_budget, get_monthly_spending_by_category],
                    system_instruction=_build_system_instruction(now_utc),
                ),
            )
        except genai_errors.APIError:
            return ChatResponse(
                reply=FALLBACK_REPLY,
                logged_transactions=logged_transactions,
                ai_fallback=True,
            )

        reply_text = (response.text or "").strip()
        if not reply_text:
            if logged_transactions:
                last_tx = logged_transactions[-1]
                reply_text = (
                    f"Logged {last_tx.description} (S${last_tx.amount_cents / 100:.2f}) "
                    f"under {last_tx.category}."
                )
            else:
                reply_text = "Done."

        return ChatResponse(
            reply=reply_text,
            logged_transactions=logged_transactions,
            ai_fallback=False,
        )


def get_chat_service(
    store: Annotated[FinanceStore, Depends(get_finance_store)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatService:
    """Provide the configured ChatService instance."""
    return cast(ChatService, GeminiChatService(store=store, settings=settings))
