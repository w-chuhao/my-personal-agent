from app.schemas import CATEGORIES, Budget, Transaction
from app.services.finance_service import (
    build_finance_summary,
    calculate_category_breakdown,
    current_singapore_month,
    filter_transactions_for_month,
    get_singapore_month,
    recent_months,
)


def test_singapore_month_bucketing_crosses_utc_midnight_boundary() -> None:
    # 2026-11-30T15:59:59Z is 2026-11-30 23:59:59+08:00 -> 2026-11
    assert get_singapore_month("2026-11-30T15:59:59Z") == "2026-11"
    # 2026-11-30T16:00:00Z is 2026-12-01 00:00:00+08:00 -> 2026-12
    assert get_singapore_month("2026-11-30T16:00:00Z") == "2026-12"


def test_recent_months_wraps_across_year_boundary() -> None:
    assert recent_months("2026-02", 4) == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_filter_transactions_for_month_orders_newest_first_and_limits() -> None:
    txs = [
        Transaction(
            id="1",
            amount_cents=500,
            category="Food",
            description="Oldest",
            occurred_at="2026-12-01T01:00:00Z",
            source="web_manual",
        ),
        Transaction(
            id="2",
            amount_cents=1250,
            category="Transport",
            description="Newest",
            occurred_at="2026-12-10T08:00:00Z",
            source="web_chat",
        ),
        Transaction(
            id="3",
            amount_cents=900,
            category="Food",
            description="Prev month",
            occurred_at="2026-11-30T15:00:00Z",
            source="web_manual",
        ),
    ]

    result = filter_transactions_for_month(txs, "2026-12", limit=1)

    assert [tx.id for tx in result] == ["2"]


def test_category_breakdown_and_summary_integer_cents_math() -> None:
    txs = [
        Transaction(
            id="t1",
            amount_cents=1250,
            category="Food",
            description="Lunch",
            occurred_at="2026-12-05T04:00:00Z",
            source="web_chat",
        ),
        Transaction(
            id="t2",
            amount_cents=1840,
            category="Transport",
            description="Grab",
            occurred_at="2026-12-06T09:00:00Z",
            source="web_manual",
        ),
        Transaction(
            id="t3",
            amount_cents=350,
            category="Food",
            description="Kopi",
            occurred_at="2026-11-30T16:30:00Z",
            source="telegram",
        ),
        Transaction(
            id="t4",
            amount_cents=5000,
            category="Shopping",
            description="Shoes",
            occurred_at="2026-11-15T10:00:00Z",
            source="web_manual",
        ),
    ]
    budgets = {
        "2026-11": Budget(month="2026-11", budget_cents=10000, currency="SGD"),
        "2026-12": Budget(month="2026-12", budget_cents=3000, currency="SGD"),
    }

    breakdown = calculate_category_breakdown([tx for tx in txs if tx.id != "t4"])
    by_cat = {item.category: item.total_cents for item in breakdown}
    assert by_cat["Food"] == 1600
    assert by_cat["Transport"] == 1840
    assert by_cat["Shopping"] == 0

    summary = build_finance_summary(txs, budgets, month="2026-12", history_months=2)
    assert summary.total_cents == 3440
    assert summary.budget_cents == 3000
    assert summary.remaining_cents == -440
    assert [(p.month, p.total_cents, p.budget_cents) for p in summary.monthly_history] == [
        ("2026-11", 5000, 10000),
        ("2026-12", 3440, 3000),
    ]


def test_groceries_category_and_available_months_in_summary() -> None:
    assert "Groceries" in CATEGORIES
    txs = [
        Transaction(
            id="g1",
            amount_cents=4250,
            category="Groceries",
            description="NTUC FairPrice",
            occurred_at="2026-10-12T05:00:00Z",
            source="web_manual",
        ),
        Transaction(
            id="g2",
            amount_cents=1500,
            category="Food",
            description="Hawker dinner",
            occurred_at="2026-12-01T11:00:00Z",
            source="web_chat",
        ),
    ]

    summary = build_finance_summary(txs, {}, month="2026-10", history_months=2)
    by_cat = {item.category: item.total_cents for item in summary.by_category}
    assert by_cat["Groceries"] == 4250
    assert by_cat["Food"] == 0

    expected_months = sorted({"2026-10", "2026-12", current_singapore_month()})
    assert summary.available_months == expected_months


def test_available_months_includes_current_month_when_no_transactions() -> None:
    summary = build_finance_summary([], {}, month=current_singapore_month(), history_months=1)
    assert summary.available_months == [current_singapore_month()]
