from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

from google.genai import errors as genai_errors
from google.genai import types

from app.config import Settings
from app.schemas import TransactionCreate
from app.services.gemini_service import GeminiChatService
from tests.test_api_finance import FakeFinanceStore


def _make_service(
    store: FakeFinanceStore,
    mock_client: MagicMock,
    now_utc: datetime | None = None,
) -> GeminiChatService:
    settings = Settings(gemini_api_key="test-key", gemini_model="gemini-3.5-flash-lite")
    if now_utc is None:
        return GeminiChatService(store=store, settings=settings, client=mock_client)
    return GeminiChatService(
        store=store,
        settings=settings,
        client=mock_client,
        now_fn=lambda: now_utc,
    )


def _tool_by_name(config: types.GenerateContentConfig, name: str) -> object:
    assert config.tools is not None
    for tool in config.tools:
        if getattr(tool, "__name__", None) == name:
            return tool
    raise AssertionError(f"Tool {name!r} not found in config.tools")


def test_log_expense_defaults_to_today_singapore_date() -> None:
    store = FakeFinanceStore()
    # 2027-01-01 18:00:00 UTC == 2027-01-02 02:00:00 Asia/Singapore
    fixed_now = datetime(2027, 1, 1, 18, 0, 0, tzinfo=UTC)

    def fake_generate_content(
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> SimpleNamespace:
        assert isinstance(config.system_instruction, str)
        assert "2027-01-02" in config.system_instruction
        assert "Asia/Singapore" in config.system_instruction

        log_expense_fn = _tool_by_name(config, "log_expense")
        assert callable(log_expense_fn)
        result = log_expense_fn(850, "Food", "Supper prata")
        assert result["month"] == "2027-01"
        return SimpleNamespace(text="Logged S$8.50 for Supper prata under Food.")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = fake_generate_content
    service = _make_service(store, mock_client, now_utc=fixed_now)

    res = service.process_message("uid-1", "spent $8.50 on supper prata", source="telegram")
    assert res.ai_fallback is False
    assert len(res.logged_transactions) == 1
    tx = res.logged_transactions[0]
    assert tx.occurred_at == "2027-01-01T18:00:00Z"
    assert tx.source == "telegram"


def test_log_expense_supports_backdated_singapore_date() -> None:
    store = FakeFinanceStore()
    fixed_now = datetime(2027, 1, 1, 6, 0, 0, tzinfo=UTC)  # 2027-01-01 14:00 SGT

    def fake_generate_content(
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> SimpleNamespace:
        log_expense_fn = _tool_by_name(config, "log_expense")
        assert callable(log_expense_fn)
        result = log_expense_fn(2400, "Transport", "Grab ride", date="2026-12-12")
        assert result["month"] == "2026-12"
        assert result["monthly_total_cents"] == 2400
        return SimpleNamespace(text="Logged S$24.00 for Grab ride on 2026-12-12.")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = fake_generate_content
    service = _make_service(store, mock_client, now_utc=fixed_now)

    res = service.process_message("uid-1", "spent $24 on Grab ride on Dec 12", source="web_chat")
    assert res.ai_fallback is False
    assert len(res.logged_transactions) == 1
    tx = res.logged_transactions[0]
    assert tx.occurred_at.startswith("2026-12-12T")
    assert tx.amount_cents == 2400


def test_log_expense_rejects_invalid_date_format() -> None:
    store = FakeFinanceStore()

    def fake_generate_content(
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> SimpleNamespace:
        log_expense_fn = _tool_by_name(config, "log_expense")
        assert callable(log_expense_fn)
        result = log_expense_fn(500, "Food", "Kopi", date="12-12-2026")
        assert "error" in result
        return SimpleNamespace(text="Invalid date.")

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = fake_generate_content
    service = _make_service(store, mock_client)

    res = service.process_message("uid-1", "kopi $5")
    assert res.logged_transactions == []


def test_get_monthly_spending_by_category_current_and_past_month() -> None:
    store = FakeFinanceStore()
    fixed_now = datetime(2027, 1, 1, 6, 0, 0, tzinfo=UTC)  # 2027-01 in SGT

    # Seed current month (2027-01) and past month (2026-12) transactions + budgets
    store.create_transaction(
        "uid-1",
        TransactionCreate(
            amount_cents=1250,
            category="Food",
            description="Lunch",
            occurred_at=datetime(2027, 1, 1, 4, 0, 0, tzinfo=UTC),
        ),
    )
    store.create_transaction(
        "uid-1",
        TransactionCreate(
            amount_cents=3000,
            category="Groceries",
            description="FairPrice",
            occurred_at=datetime(2027, 1, 1, 5, 0, 0, tzinfo=UTC),
        ),
    )
    store.upsert_budget("uid-1", "2027-01", 150000)

    store.create_transaction(
        "uid-1",
        TransactionCreate(
            amount_cents=4500,
            category="Shopping",
            description="Shoes",
            occurred_at=datetime(2026, 12, 20, 4, 0, 0, tzinfo=UTC),
        ),
    )

    def fake_generate_content(
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> SimpleNamespace:
        breakdown_fn = _tool_by_name(config, "get_monthly_spending_by_category")
        assert callable(breakdown_fn)

        current_res = breakdown_fn()
        assert current_res["month"] == "2027-01"
        assert current_res["total_cents"] == 4250
        assert current_res["monthly_budget_cents"] == 150000
        assert current_res["by_category"]["Food"] == 1250
        assert current_res["by_category"]["Groceries"] == 3000
        assert current_res["by_category"]["Transport"] == 0

        past_res = breakdown_fn(month="2026-12")
        assert past_res["month"] == "2026-12"
        assert past_res["total_cents"] == 4500
        assert past_res["monthly_budget_cents"] is None
        assert past_res["by_category"]["Shopping"] == 4500

        return SimpleNamespace(
            text="Jan 2027: S$42.50 / S$1,500.00 (Food S$12.50, Groceries S$30.00)."
        )

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = fake_generate_content
    service = _make_service(store, mock_client, now_utc=fixed_now)

    res = service.process_message("uid-1", "how much did I spend by category?")
    assert res.ai_fallback is False
    assert "S$42.50" in res.reply


def test_gemini_429_returns_fallback() -> None:
    store = FakeFinanceStore()
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = genai_errors.APIError(
        429,
        {"error": {"message": "Quota exceeded"}},
    )
    service = _make_service(store, mock_client)

    res = service.process_message("uid-1", "how much did I spend this month?")
    assert res.ai_fallback is True
    assert res.logged_transactions == []
    assert "rate limits" in res.reply.lower()
