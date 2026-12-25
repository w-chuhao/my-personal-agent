from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import AuthenticatedOwner, get_current_owner
from app.config import get_settings
from app.routers import budgets, chat, telegram, transactions
from app.schemas import (
    AuthMeResponse,
    DryRunMessageRequest,
    DryRunMessageResponse,
    HealthResponse,
)

settings = get_settings()

app = FastAPI(title="Lumi API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(transactions.router)
app.include_router(budgets.router)
app.include_router(chat.router)
app.include_router(telegram.router)


@app.get("/api/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(status="ok")


@app.post("/api/dry-run/message", response_model=DryRunMessageResponse)
def dry_run_message(payload: DryRunMessageRequest) -> DryRunMessageResponse:
    """Echo the submitted message through the mocked dry-run endpoint."""
    return DryRunMessageResponse(reply=f"Received: {payload.message}")


@app.get("/api/auth/me", response_model=AuthMeResponse)
def auth_me(
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
) -> AuthMeResponse:
    """Return the server-verified owner identity for auth smoke testing."""
    return AuthMeResponse(uid=owner.uid, email=owner.email)
