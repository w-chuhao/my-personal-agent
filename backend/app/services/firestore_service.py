from typing import Annotated, Protocol, cast

from fastapi import Depends
from firebase_admin import firestore
from google.cloud.firestore_v1 import Client as FirestoreClient

from app.auth import ensure_firebase_app
from app.config import Settings, get_settings
from app.schemas import (
    Budget,
    Category,
    Transaction,
    TransactionCreate,
    TransactionSource,
    TransactionUpdate,
)
from app.services.finance_service import to_utc_iso


class FinanceStore(Protocol):
    """Persistence boundary for user transactions and monthly budgets."""

    def list_transactions(self, uid: str) -> list[Transaction]:
        """Return all transactions for a user."""
        ...

    def create_transaction(
        self,
        uid: str,
        data: TransactionCreate,
        source: TransactionSource = "web_manual",
    ) -> Transaction:
        """Persist a new transaction for a user."""
        ...

    def update_transaction(
        self,
        uid: str,
        transaction_id: str,
        data: TransactionUpdate,
    ) -> Transaction | None:
        """Update an existing transaction; return None if not found."""
        ...

    def delete_transaction(self, uid: str, transaction_id: str) -> bool:
        """Delete a transaction; return True if it existed."""
        ...

    def get_budget(self, uid: str, month: str) -> Budget | None:
        """Fetch a user's budget for YYYY-MM, or None if unset."""
        ...

    def upsert_budget(
        self,
        uid: str,
        month: str,
        budget_cents: int,
        currency: str = "SGD",
    ) -> Budget:
        """Create or update a user's budget for YYYY-MM."""
        ...

    def list_budgets(self, uid: str) -> dict[str, Budget]:
        """Return all budgets for a user keyed by YYYY-MM."""
        ...


class FirestoreFinanceStore:
    """Firestore implementation of FinanceStore scoped under users/{uid}."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: FirestoreClient | None = None

    def _get_client(self) -> FirestoreClient:
        if self._client is None:
            app = ensure_firebase_app(self._settings)
            self._client = cast(FirestoreClient, firestore.client(app=app))
        return self._client

    def list_transactions(self, uid: str) -> list[Transaction]:
        docs = (
            self._get_client()
            .collection("users")
            .document(uid)
            .collection("transactions")
            .stream()
        )
        transactions: list[Transaction] = []
        for doc in docs:
            payload = doc.to_dict()
            if payload is None:
                continue
            transactions.append(
                Transaction(
                    id=doc.id,
                    amount_cents=int(payload["amount_cents"]),
                    currency=str(payload.get("currency", "SGD")),
                    category=cast(Category, str(payload["category"])),
                    description=str(payload["description"]),
                    occurred_at=str(payload["occurred_at"]),
                    source=cast(TransactionSource, str(payload.get("source", "web_manual"))),
                )
            )
        return transactions

    def create_transaction(
        self,
        uid: str,
        data: TransactionCreate,
        source: TransactionSource = "web_manual",
    ) -> Transaction:
        col_ref = (
            self._get_client()
            .collection("users")
            .document(uid)
            .collection("transactions")
        )
        doc_ref = col_ref.document()
        occurred_at = to_utc_iso(data.occurred_at)
        record = {
            "amount_cents": data.amount_cents,
            "currency": data.currency,
            "category": data.category,
            "description": data.description.strip(),
            "occurred_at": occurred_at,
            "source": source,
        }
        doc_ref.set(record)
        return Transaction(
            id=doc_ref.id,
            amount_cents=data.amount_cents,
            currency=data.currency,
            category=data.category,
            description=data.description.strip(),
            occurred_at=occurred_at,
            source=source,
        )

    def update_transaction(
        self,
        uid: str,
        transaction_id: str,
        data: TransactionUpdate,
    ) -> Transaction | None:
        doc_ref = (
            self._get_client()
            .collection("users")
            .document(uid)
            .collection("transactions")
            .document(transaction_id)
        )
        snapshot = doc_ref.get()
        if not snapshot.exists:
            return None

        existing = snapshot.to_dict() or {}
        updates: dict[str, object] = {}
        if data.amount_cents is not None:
            updates["amount_cents"] = data.amount_cents
        if data.category is not None:
            updates["category"] = data.category
        if data.description is not None:
            updates["description"] = data.description.strip()
        if data.occurred_at is not None:
            updates["occurred_at"] = to_utc_iso(data.occurred_at)

        if updates:
            doc_ref.update(updates)
            existing.update(updates)

        return Transaction(
            id=snapshot.id,
            amount_cents=int(existing["amount_cents"]),
            currency=str(existing.get("currency", "SGD")),
            category=cast(Category, str(existing["category"])),
            description=str(existing["description"]),
            occurred_at=str(existing["occurred_at"]),
            source=cast(TransactionSource, str(existing.get("source", "web_manual"))),
        )

    def delete_transaction(self, uid: str, transaction_id: str) -> bool:
        doc_ref = (
            self._get_client()
            .collection("users")
            .document(uid)
            .collection("transactions")
            .document(transaction_id)
        )
        snapshot = doc_ref.get()
        if not snapshot.exists:
            return False
        doc_ref.delete()
        return True

    def get_budget(self, uid: str, month: str) -> Budget | None:
        doc_ref = (
            self._get_client()
            .collection("users")
            .document(uid)
            .collection("budgets")
            .document(month)
        )
        snapshot = doc_ref.get()
        if not snapshot.exists:
            return None
        payload = snapshot.to_dict() or {}
        return Budget(
            month=month,
            budget_cents=int(payload["budget_cents"]),
            currency=str(payload.get("currency", "SGD")),
        )

    def upsert_budget(
        self,
        uid: str,
        month: str,
        budget_cents: int,
        currency: str = "SGD",
    ) -> Budget:
        doc_ref = (
            self._get_client()
            .collection("users")
            .document(uid)
            .collection("budgets")
            .document(month)
        )
        doc_ref.set({"budget_cents": budget_cents, "currency": currency})
        return Budget(month=month, budget_cents=budget_cents, currency=currency)

    def list_budgets(self, uid: str) -> dict[str, Budget]:
        docs = (
            self._get_client()
            .collection("users")
            .document(uid)
            .collection("budgets")
            .stream()
        )
        budgets: dict[str, Budget] = {}
        for doc in docs:
            payload = doc.to_dict()
            if payload is None:
                continue
            budgets[doc.id] = Budget(
                month=doc.id,
                budget_cents=int(payload["budget_cents"]),
                currency=str(payload.get("currency", "SGD")),
            )
        return budgets


def get_finance_store(
    settings: Annotated[Settings, Depends(get_settings)],
) -> FinanceStore:
    """Provide the configured FinanceStore instance."""
    return FirestoreFinanceStore(settings)
