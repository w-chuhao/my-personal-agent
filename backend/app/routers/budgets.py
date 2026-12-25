from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.auth import AuthenticatedOwner, get_current_owner
from app.schemas import (
    MONTH_PATTERN,
    Budget,
    BudgetUpdateRequest,
    FinanceSummary,
)
from app.services.finance_service import build_finance_summary, current_singapore_month
from app.services.firestore_service import FinanceStore, get_finance_store

router = APIRouter(prefix="/api", tags=["budgets"])


@router.get("/budgets/{month}", response_model=Budget)
def get_budget(
    month: Annotated[str, Path(pattern=MONTH_PATTERN)],
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    store: Annotated[FinanceStore, Depends(get_finance_store)],
) -> Budget:
    """Get the overall monthly budget for YYYY-MM."""
    budget = store.get_budget(owner.uid, month)
    if budget is None:
        return Budget(month=month, budget_cents=0, currency="SGD")
    return budget


@router.put("/budgets/{month}", response_model=Budget)
def upsert_budget(
    month: Annotated[str, Path(pattern=MONTH_PATTERN)],
    payload: BudgetUpdateRequest,
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    store: Annotated[FinanceStore, Depends(get_finance_store)],
) -> Budget:
    """Set or update the overall monthly budget for YYYY-MM."""
    return store.upsert_budget(owner.uid, month, payload.budget_cents)


@router.get("/summary", response_model=FinanceSummary)
def get_summary(
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    store: Annotated[FinanceStore, Depends(get_finance_store)],
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
    history_months: Annotated[int, Query(ge=1, le=12)] = 6,
) -> FinanceSummary:
    """Get monthly spending total, budget progress, category breakdown, and MoM history."""
    target_month = month if month is not None else current_singapore_month()
    transactions = store.list_transactions(owner.uid)
    budgets_by_month = store.list_budgets(owner.uid)
    return build_finance_summary(
        transactions=transactions,
        budgets_by_month=budgets_by_month,
        month=target_month,
        history_months=history_months,
    )
