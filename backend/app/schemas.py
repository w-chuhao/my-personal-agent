from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal[
    "Food",
    "Groceries",
    "Transport",
    "Shopping",
    "Bills",
    "Entertainment",
    "Other",
]
TransactionSource = Literal["web_chat", "web_manual", "telegram"]
CATEGORIES: tuple[Category, ...] = (
    "Food",
    "Groceries",
    "Transport",
    "Shopping",
    "Bills",
    "Entertainment",
    "Other",
)
MONTH_PATTERN = r"^\d{4}-\d{2}$"


class HealthResponse(BaseModel):
    """Response payload for the health check endpoint."""

    status: str


class DryRunMessageRequest(BaseModel):
    """Request payload for the mocked dry-run message endpoint."""

    message: str = Field(..., min_length=1, max_length=500)


class DryRunMessageResponse(BaseModel):
    """Response payload for the mocked dry-run message endpoint."""

    reply: str


class AuthMeResponse(BaseModel):
    """Response payload for the authenticated owner smoke endpoint."""

    uid: str
    email: str


class Transaction(BaseModel):
    """Persisted expense transaction."""

    id: str
    amount_cents: int = Field(..., ge=1)
    currency: str = "SGD"
    category: Category
    description: str = Field(..., min_length=1, max_length=200)
    occurred_at: str
    source: TransactionSource


class TransactionCreate(BaseModel):
    """Request payload for creating a transaction."""

    amount_cents: int = Field(..., ge=1)
    currency: str = "SGD"
    category: Category
    description: str = Field(..., min_length=1, max_length=200)
    occurred_at: datetime | None = None


class TransactionUpdate(BaseModel):
    """Request payload for partially updating a transaction."""

    amount_cents: int | None = Field(default=None, ge=1)
    category: Category | None = None
    description: str | None = Field(default=None, min_length=1, max_length=200)
    occurred_at: datetime | None = None


class TransactionListResponse(BaseModel):
    """Response payload for listing transactions."""

    transactions: list[Transaction]


class Budget(BaseModel):
    """Overall monthly budget."""

    month: str = Field(..., pattern=MONTH_PATTERN)
    budget_cents: int = Field(..., ge=0)
    currency: str = "SGD"


class BudgetUpdateRequest(BaseModel):
    """Request payload for setting or updating a monthly budget."""

    budget_cents: int = Field(..., ge=0)


class CategoryTotal(BaseModel):
    """Aggregated spending total for a single category."""

    category: Category
    total_cents: int = Field(..., ge=0)


class MonthlyHistoryPoint(BaseModel):
    """Monthly spending and budget point for month-over-month comparison."""

    month: str = Field(..., pattern=MONTH_PATTERN)
    total_cents: int = Field(..., ge=0)
    budget_cents: int | None = None


class FinanceSummary(BaseModel):
    """Aggregated monthly spending, budget progress, and MoM history."""

    month: str = Field(..., pattern=MONTH_PATTERN)
    currency: str = "SGD"
    total_cents: int = Field(..., ge=0)
    budget_cents: int | None = None
    remaining_cents: int | None = None
    by_category: list[CategoryTotal]
    monthly_history: list[MonthlyHistoryPoint]
    available_months: list[str]


class ChatRequest(BaseModel):
    """Request payload for natural-language finance chat."""

    message: str = Field(..., min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    """Response payload for natural-language finance chat."""

    reply: str
    logged_transactions: list[Transaction]
    ai_fallback: bool


class TelegramLinkTokenResponse(BaseModel):
    """Response payload for generating a single-use Telegram link token."""

    token: str
    expires_at: str


class TelegramUser(BaseModel):
    """Subset of Telegram User object."""

    id: int
    username: str | None = None


class TelegramChat(BaseModel):
    """Subset of Telegram Chat object."""

    id: int
    type: str | None = None


class TelegramMessage(BaseModel):
    """Subset of Telegram Message object."""

    message_id: int | None = None
    chat: TelegramChat
    from_user: TelegramUser | None = Field(default=None, alias="from")
    text: str | None = None


class TelegramUpdate(BaseModel):
    """Subset of Telegram Bot API Update payload."""

    update_id: int
    message: TelegramMessage | None = None


class TelegramWebhookResponse(BaseModel):
    """Response payload returned by the Telegram webhook endpoint."""

    ok: bool = True
    status: str
    reply: str | None = None
