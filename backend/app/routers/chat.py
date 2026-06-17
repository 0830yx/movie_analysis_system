import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ..auth import get_current_user, require_user
from ..services.chat_history import ChatHistoryService
from ..services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessage(BaseModel):
    role: str
    content: str = Field(default="", max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=24)


@router.get("/config")
def chat_config():
    return ChatService.config()


@router.get("/history")
def chat_history(user=Depends(require_user)):
    return {"items": ChatHistoryService.list_messages(user["id"])}


@router.delete("/history")
def clear_chat_history(user=Depends(require_user)):
    ChatHistoryService.clear(user["id"])
    return {"message": "对话已清空"}


@router.post("")
def chat(body: ChatRequest, user=Depends(get_current_user)):
    user_id = user["id"] if user else None
    history = [{"role": m.role, "content": m.content} for m in body.history]
    return ChatService.answer(body.message.strip(), history, user_id)


@router.post("/stream")
def chat_stream(body: ChatRequest, user=Depends(get_current_user)):
    user_id = user["id"] if user else None
    history = [{"role": m.role, "content": m.content} for m in body.history]

    def event_stream():
        for event in ChatService.stream_answer(body.message.strip(), history, user_id):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
