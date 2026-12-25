import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.auth import AuthenticatedOwner, get_current_owner
from app.config import Settings, get_settings
from app.schemas import TelegramLinkTokenResponse, TelegramUpdate, TelegramWebhookResponse
from app.services.telegram_service import TelegramService, get_telegram_service

router = APIRouter(prefix="/api/telegram", tags=["telegram"])


@router.post("/link-token", response_model=TelegramLinkTokenResponse)
def create_link_token(
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    telegram_service: Annotated[TelegramService, Depends(get_telegram_service)],
) -> TelegramLinkTokenResponse:
    """Generate a short-lived single-use token to link a Telegram chat to the owner uid."""
    return telegram_service.generate_link_token(owner.uid)


@router.post("/webhook", response_model=TelegramWebhookResponse)
def telegram_webhook(
    payload: TelegramUpdate,
    settings: Annotated[Settings, Depends(get_settings)],
    telegram_service: Annotated[TelegramService, Depends(get_telegram_service)],
    x_telegram_bot_api_secret_token: Annotated[
        str | None,
        Header(alias="X-Telegram-Bot-Api-Secret-Token"),
    ] = None,
) -> TelegramWebhookResponse:
    """Receive Telegram Bot API webhook updates after validating the secret header."""
    expected_secret = (settings.telegram_webhook_secret or "").strip()
    provided_secret = (x_telegram_bot_api_secret_token or "").strip()

    if not expected_secret or not secrets.compare_digest(provided_secret, expected_secret):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Telegram secret header",
        )

    return telegram_service.handle_webhook(payload)
