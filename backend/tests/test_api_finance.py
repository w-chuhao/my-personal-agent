from collections.abc import Generator
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
from google.genai import types

from app.auth import AuthenticatedOwner, get_current_owner
from app.config import Settings
from app.main import app
from app.schemas import (
    Budget,
    Transaction,
    TransactionCreate,
    TransactionSource,
    TransactionUpdate,
)
from app.services.finance_service import current_singapore_month, to_utc_iso
from app.services.firestore_service import get_finance_store
from app.services.gemini_service import (
    SYSTEM_INSTRUCTION,
    GeminiChatService,
    get_chat_service,
    strip_pii,
)


class FakeFinanceStore:
    """In-memory FinanceStore implementation for fast isolated API tests."""

    def __init__(self) -> None:
        self._transactions: dict[str, dict[str, Transaction]] = {}
        self._budgets: dict[str, dict[str, Budget]] = {}
        self._seq = 0

    def list_transactions(self, uid: str) -> list[Transaction]:
        return list(self._transactions.get(uid, {}).values())

    def create_transaction(
        self,
        uid: str,
        data: TransactionCreate,
        source: TransactionSource = "web_manual",
    ) -> Transaction:
        self._seq += 1
        tx_id = f"tx-{self._seq}"
        tx = Transaction(
            id=tx_id,
            amount_cents=data.amount_cents,
            currency=data.currency,
            category=data.category,
            description=data.description.strip(),
            occurred_at=to_utc_iso(data.occurred_at),
            source=source,
        )
        self._transactions.setdefault(uid, {})[tx_id] = tx
        return tx

    def update_transaction(
        self,
        uid: str,
        transaction_id: str,
        data: TransactionUpdate,
    ) -> Transaction | None:
        user_txs = self._transactions.get(uid, {})
        existing = user_txs.get(transaction_id)
        if existing is None:
            return None
        updated = Transaction(
            id=existing.id,
            amount_cents=(
                data.amount_cents if data.amount_cents is not None else existing.amount_cents
            ),
            currency=existing.currency,
            category=data.category if data.category is not None else existing.category,
            description=(
                data.description.strip()
                if data.description is not None
                else existing.description
            ),
            occurred_at=(
                to_utc_iso(data.occurred_at)
                if data.occurred_at is not None
                else existing.occurred_at
            ),
            source=existing.source,
        )
        user_txs[transaction_id] = updated
        return updated

    def delete_transaction(self, uid: str, transaction_id: str) -> bool:
        user_txs = self._transactions.get(uid, {})
        return user_txs.pop(transaction_id, None) is not None

    def get_budget(self, uid: str, month: str) -> Budget | None:
        return self._budgets.get(uid, {}).get(month)

    def upsert_budget(
        self,
        uid: str,
        month: str,
        budget_cents: int,
        currency: str = "SGD",
    ) -> Budget:
        budget = Budget(month=month, budget_cents=budget_cents, currency=currency)
        self._budgets.setdefault(uid, {})[month] = budget
        return budget

    def list_budgets(self, uid: str) -> dict[str, Budget]:
        return dict(self._budgets.get(uid, {}))


@pytest.fixture(autouse=True)
def reset_overrides() -> Generator[None, None, None]:
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


def _override_owner_and_store(store: FakeFinanceStore) -> None:
    app.dependency_overrides[get_current_owner] = lambda: AuthenticatedOwner(
        uid="owner-uid",
        email="owner@example.com",
        email_verified=True,
    )
    app.dependency_overrides[get_finance_store] = lambda: store


def test_finance_endpoints_require_authentication() -> None:
    assert client.get("/api/transactions").status_code == 401
    assert client.post(
        "/api/transactions",
        json={"amount_cents": 100, "category": "Food", "description": "Tea"},
    ).status_code == 401
    assert client.get("/api/budgets/2026-12").status_code == 401
    assert client.get("/api/summary").status_code == 401
    assert client.post("/api/chat/message", json={"message": "lunch 10"}).status_code == 401


def test_transaction_crud_and_not_found_handling() -> None:
    store = FakeFinanceStore()
    _override_owner_and_store(store)

    created = client.post(
        "/api/transactions",
        json={
            "amount_cents": 1250,
            "category": "Food",
            "description": "Chicken rice",
            "occurred_at": "2026-12-10T04:30:00Z",
        },
    )
    assert created.status_code == 201
    tx_id = created.json()["id"]
    assert created.json()["source"] == "web_manual"

    listed = client.get("/api/transactions?month=2026-12")
    assert listed.status_code == 200
    assert len(listed.json()["transactions"]) == 1

    patched = client.patch(
        f"/api/transactions/{tx_id}",
        json={"amount_cents": 1350, "description": "Chicken rice + egg"},
    )
    assert patched.status_code == 200
    assert patched.json()["amount_cents"] == 1350
    assert patched.json()["description"] == "Chicken rice + egg"

    missing_patch = client.patch("/api/transactions/does-not-exist", json={"amount_cents": 500})
    assert missing_patch.status_code == 404

    deleted = client.delete(f"/api/transactions/{tx_id}")
    assert deleted.status_code == 204
    assert client.delete(f"/api/transactions/{tx_id}").status_code == 404


def test_budgets_and_summary_endpoints() -> None:
    store = FakeFinanceStore()
    _override_owner_and_store(store)

    initial_budget = client.get("/api/budgets/2026-12")
    assert initial_budget.status_code == 200
    assert initial_budget.json() == {"month": "2026-12", "budget_cents": 0, "currency": "SGD"}

    updated_budget = client.put("/api/budgets/2026-12", json={"budget_cents": 150000})
    assert updated_budget.status_code == 200
    assert updated_budget.json() == {"month": "2026-12", "budget_cents": 150000, "currency": "SGD"}

    client.post(
        "/api/transactions",
        json={
            "amount_cents": 2500,
            "category": "Transport",
            "description": "MRT top up",
            "occurred_at": "2026-12-08T02:00:00Z",
        },
    )

    summary = client.get("/api/summary?month=2026-12&history_months=2")
    assert summary.status_code == 200
    body = summary.json()
    assert body["total_cents"] == 2500
    assert body["budget_cents"] == 150000
    assert body["remaining_cents"] == 147500
    assert len(body["monthly_history"]) == 2


def test_strip_pii_redacts_sensitive_tokens_and_preserves_amounts() -> None:
    raw = (
        "Paid $12.50 at cafe, email me at alice@example.com "
        "or call +65 9123 4567 card 4111-2222-3333-4444"
    )
    sanitized = strip_pii(raw)

    assert "$12.50" in sanitized
    assert "alice@example.com" not in sanitized
    assert "9123 4567" not in sanitized
    assert "4111-2222-3333-4444" not in sanitized
    assert "[EMAIL]" in sanitized
    assert "[PHONE]" in sanitized
    assert "[ACCOUNT]" in sanitized


def test_gemini_chat_tool_calling_logs_expense_immediately() -> None:
    store = FakeFinanceStore()
    _override_owner_and_store(store)

    def fake_generate_content(
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> SimpleNamespace:
        assert model == "gemini-3.5-flash-lite"
        assert "alice@example.com" not in contents
        assert config.tools is not None
        log_expense_fn = config.tools[0]
        assert callable(log_expense_fn)
        log_expense_fn(1250, "Food", "Chicken rice lunch")
        return SimpleNamespace(text="Logged S$12.50 for Chicken rice lunch under Food.")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = fake_generate_content

    service = GeminiChatService(
        store=store,
        settings=Settings(gemini_api_key="test-key", gemini_model="gemini-3.5-flash-lite"),
        client=mock_client,
    )
    app.dependency_overrides[get_chat_service] = lambda: service

    response = client.post(
        "/api/chat/message",
        json={"message": "spent $12.50 on Chicken rice lunch (receipt to alice@example.com)"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ai_fallback"] is False
    assert len(data["logged_transactions"]) == 1
    assert data["logged_transactions"][0]["amount_cents"] == 1250
    assert data["logged_transactions"][0]["source"] == "web_chat"
    assert len(store.list_transactions("owner-uid")) == 1


def test_gemini_chat_429_returns_graceful_fallback() -> None:
    store = FakeFinanceStore()
    _override_owner_and_store(store)

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = genai_errors.APIError(
        429,
        {"error": {"message": "Quota exceeded"}},
    )

    service = GeminiChatService(
        store=store,
        settings=Settings(gemini_api_key="test-key", gemini_model="gemini-3.5-flash-lite"),
        client=mock_client,
    )
    app.dependency_overrides[get_chat_service] = lambda: service

    response = client.post("/api/chat/message", json={"message": "spent $12.50 on lunch"})
    assert response.status_code == 200
    data = response.json()
    assert data["ai_fallback"] is True
    assert data["logged_transactions"] == []
    assert "rate limits" in data["reply"].lower()


def test_past_month_groceries_transaction_rolls_up_into_summary_and_available_months() -> None:
    store = FakeFinanceStore()
    _override_owner_and_store(store)

    created = client.post(
        "/api/transactions",
        json={
            "amount_cents": 4250,
            "category": "Groceries",
            "description": "Cold Storage receipt",
            "occurred_at": "2026-10-15T10:00:00Z",
        },
    )
    assert created.status_code == 201
    assert created.json()["category"] == "Groceries"
    assert created.json()["occurred_at"] == "2026-10-15T10:00:00Z"

    summary_resp = client.get("/api/summary?month=2026-10")
    assert summary_resp.status_code == 200
    body = summary_resp.json()
    assert body["month"] == "2026-10"
    assert body["total_cents"] == 4250
    by_cat = {item["category"]: item["total_cents"] for item in body["by_category"]}
    assert by_cat["Groceries"] == 4250
    assert body["available_months"] == sorted({"2026-10", current_singapore_month()})


def test_gemini_chat_recognizes_groceries_category() -> None:
    store = FakeFinanceStore()
    _override_owner_and_store(store)

    assert "Groceries" in SYSTEM_INSTRUCTION

    def fake_generate_content(
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> SimpleNamespace:
        assert config.tools is not None
        log_expense_fn = config.tools[0]
        assert callable(log_expense_fn)
        assert log_expense_fn.__doc__ is not None
        assert "Groceries" in log_expense_fn.__doc__
        log_expense_fn(3120, "Groceries", "FairPrice groceries")
        return SimpleNamespace(text="Logged S$31.20 under Groceries.")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = fake_generate_content

    service = GeminiChatService(
        store=store,
        settings=Settings(gemini_api_key="test-key", gemini_model="gemini-3.5-flash-lite"),
        client=mock_client,
    )
    app.dependency_overrides[get_chat_service] = lambda: service

    response = client.post("/api/chat/message", json={"message": "bought groceries $31.20"})
    assert response.status_code == 200
    data = response.json()
    assert len(data["logged_transactions"]) == 1
    assert data["logged_transactions"][0]["category"] == "Groceries"
