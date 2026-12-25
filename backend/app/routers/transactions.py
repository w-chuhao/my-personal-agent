from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.auth import AuthenticatedOwner, get_current_owner
from app.schemas import (
    MONTH_PATTERN,
    Transaction,
    TransactionCreate,
    TransactionListResponse,
    TransactionUpdate,
)
from app.services.finance_service import current_singapore_month, filter_transactions_for_month
from app.services.firestore_service import FinanceStore, get_finance_store

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    store: Annotated[FinanceStore, Depends(get_finance_store)],
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> TransactionListResponse:
    """List transactions for the specified Asia/Singapore month, newest first."""
    target_month = month if month is not None else current_singapore_month()
    all_transactions = store.list_transactions(owner.uid)
    filtered = filter_transactions_for_month(all_transactions, target_month, limit=limit)
    return TransactionListResponse(transactions=filtered)


@router.post("", response_model=Transaction, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    store: Annotated[FinanceStore, Depends(get_finance_store)],
) -> Transaction:
    """Create a transaction manually."""
    return store.create_transaction(owner.uid, payload, source="web_manual")


@router.patch("/{transaction_id}", response_model=Transaction)
def update_transaction(
    transaction_id: str,
    payload: TransactionUpdate,
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    store: Annotated[FinanceStore, Depends(get_finance_store)],
) -> Transaction:
    """Edit an existing transaction."""
    updated = store.update_transaction(owner.uid, transaction_id, payload)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    return updated


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: str,
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    store: Annotated[FinanceStore, Depends(get_finance_store)],
) -> Response:
    """Delete a transaction."""
    deleted = store.delete_transaction(owner.uid, transaction_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
