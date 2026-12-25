from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth import AuthenticatedOwner, get_current_owner
from app.schemas import ChatRequest, ChatResponse
from app.services.gemini_service import ChatService, get_chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/message", response_model=ChatResponse)
def post_chat_message(
    payload: ChatRequest,
    owner: Annotated[AuthenticatedOwner, Depends(get_current_owner)],
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatResponse:
    """Process natural-language finance chat via Gemini tool calling."""
    return chat_service.process_message(owner.uid, payload.message, source="web_chat")
