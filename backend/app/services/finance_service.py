from datetime import UTC, datetime, timedelta, timezone

from app.schemas import (
    CATEGORIES,
    Budget,
    Category,
    CategoryTotal,
    FinanceSummary,
    MonthlyHistoryPoint,
    Transaction,
)

# Asia/Singapore is permanently UTC+8 (no DST). Using fixed offset avoids OS tzdata gaps.
SINGAPORE_TZ = timezone(timedelta(hours=8), name="Asia/Singapore")


def to_utc_iso(dt: datetime | None = None) -> str:
    """Convert a datetime (or current UTC time) to canonical ISO-8601 UTC string."""
    target = dt if dt is not None else datetime.now(UTC)
    if target.tzinfo is None:
        target = target.replace(tzinfo=UTC)
    else:
        target = target.astimezone(UTC)
    return target.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc_datetime(occurred_at: str) -> datetime:
    """Parse an ISO-8601 UTC timestamp string into an aware UTC datetime."""
    normalized = occurred_at.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def get_singapore_month(occurred_at: str) -> str:
    """Return the YYYY-MM bucket in Asia/Singapore (UTC+8) for a UTC timestamp."""
    utc_dt = parse_utc_datetime(occurred_at)
    sg_dt = utc_dt.astimezone(SINGAPORE_TZ)
    return sg_dt.strftime("%Y-%m")


def current_singapore_month(now: datetime | None = None) -> str:
    """Return the current YYYY-MM month in Asia/Singapore (UTC+8)."""
    ref = now if now is not None else datetime.now(UTC)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=UTC)
    return ref.astimezone(SINGAPORE_TZ).strftime("%Y-%m")


def recent_months(target_month: str, count: int) -> list[str]:
    """Return `count` consecutive YYYY-MM months ending at `target_month`, oldest first."""
    year_str, month_str = target_month.split("-")
    year = int(year_str)
    month = int(month_str)

    months: list[str] = []
    for offset in range(count - 1, -1, -1):
        total_months = (year * 12 + (month - 1)) - offset
        item_year, zero_month = divmod(total_months, 12)
        months.append(f"{item_year:04d}-{zero_month + 1:02d}")
    return months


def filter_transactions_for_month(
    transactions: list[Transaction],
    month: str,
    limit: int = 50,
) -> list[Transaction]:
    """Filter transactions by Asia/Singapore month and sort newest first."""
    matching = [tx for tx in transactions if get_singapore_month(tx.occurred_at) == month]
    matching.sort(key=lambda tx: parse_utc_datetime(tx.occurred_at), reverse=True)
    return matching[:limit]


def calculate_category_breakdown(transactions: list[Transaction]) -> list[CategoryTotal]:
    """Compute deterministic integer-cents totals for every canonical category."""
    totals: dict[Category, int] = dict.fromkeys(CATEGORIES, 0)
    for tx in transactions:
        totals[tx.category] += tx.amount_cents
    return [CategoryTotal(category=cat, total_cents=totals[cat]) for cat in CATEGORIES]


def build_finance_summary(
    transactions: list[Transaction],
    budgets_by_month: dict[str, Budget],
    month: str,
    history_months: int = 6,
) -> FinanceSummary:
    """Build monthly total, budget progress, category breakdown, and MoM history."""
    monthly_totals: dict[str, int] = {}
    for tx in transactions:
        tx_month = get_singapore_month(tx.occurred_at)
        monthly_totals[tx_month] = monthly_totals.get(tx_month, 0) + tx.amount_cents

    month_txs = [tx for tx in transactions if get_singapore_month(tx.occurred_at) == month]
    total_cents = monthly_totals.get(month, 0)

    budget_record = budgets_by_month.get(month)
    budget_cents = budget_record.budget_cents if budget_record is not None else None
    remaining_cents = (budget_cents - total_cents) if budget_cents is not None else None

    history = [
        MonthlyHistoryPoint(
            month=hist_month,
            total_cents=monthly_totals.get(hist_month, 0),
            budget_cents=(
                budgets_by_month[hist_month].budget_cents
                if hist_month in budgets_by_month
                else None
            ),
        )
        for hist_month in recent_months(month, history_months)
    ]

    available_months = sorted({*monthly_totals.keys(), current_singapore_month()})

    return FinanceSummary(
        month=month,
        currency="SGD",
        total_cents=total_cents,
        budget_cents=budget_cents,
        remaining_cents=remaining_cents,
        by_category=calculate_category_breakdown(month_txs),
        monthly_history=history,
        available_months=available_months,
    )
