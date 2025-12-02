import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from starlette.responses import StreamingResponse

from core.llm.llm_service import ask_llm, stream_llm
from core.llm.title_service import summarize_title_to_15_chars
from core.repository.chat_session_repository import update_chat_session_title
from core.streaming import wrap_sse_stream
from models.chat import AiChatResponse, AiChatRequest

router = APIRouter(prefix="/api")


@router.post("/ai/chat", response_model=AiChatResponse)
async def ai_chat(req: AiChatRequest):
    try:
        answer = await ask_llm(req.provider, req.question, req.session_id)
        return AiChatResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/chat/stream")
async def ai_chat_stream(req: AiChatRequest):
    workflow_start_time = datetime.now(timezone.utc)
    agent_name = req.provider

    if req.is_first:
        async def update_title_async():
            try:
                title = await summarize_title_to_15_chars(req.question)
                if title:
                    await update_chat_session_title(req.session_id, title)
            except Exception as e:
                print(f"[update_title_async] error: {e}")

        asyncio.create_task(update_title_async())

    async def text_stream():
        async for chunk in stream_llm(req.provider, req.question, req.session_id):
            yield chunk

    return StreamingResponse(wrap_sse_stream(text_stream()), media_type="text/event-stream")
