import asyncio
from datetime import datetime, timezone
from http.server import HTTPServer

from fastapi import APIRouter, HTTPException
from starlette.responses import StreamingResponse

from core.llm.langchain_gemini_chat import ask_langchain_gemini, stream_langchain_gemini
from core.llm.langchain_rag_chat import stream_langchain_rag
from core.llm.llm_service import ask_llm, stream_llm
from core.llm.title_service import summarize_title_to_15_chars
from core.repository.chat_session_repository import update_chat_session_title
from core.streaming import wrap_sse_stream, wrap_json_sse_stream
from core.workflow.gemini_workflow import generate_gemini_rag_stream_internal
from models.chat import AiChatResponse, AiChatRequest

router = APIRouter(prefix="/api")

async def create_gemini_rag_sse_generator(req: AiChatRequest):
    """
    temp.py의 create_sse_generator를 단순화한 Gemini RAG 전용 버전.
    내부적으로 generate_gemini_rag_stream_internal을 호출하고,
    JSON 이벤트를 그대로 SSE로 내보냄.
    """
    async for event in generate_gemini_rag_stream_internal(req):
        # text 이벤트는 그대로 내보내고,
        # 필요하다면 여기에서 response_type=text/image 같은 필드를 추가할 수 있음
        yield event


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


@router.post("/ai/langchain-chat", response_model=AiChatResponse)
async def ai_langchain_chat(req: AiChatRequest) -> AiChatResponse:
    if req.provider != "gemini":
        raise HTTPException(
            status_code=400,
            detail="LangChain endpoint only supports provider='gemini'"
        )

    try:
        answer = await ask_langchain_gemini(req.question, req.session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LangChain chat error: {e}")

    return AiChatResponse(answer=answer)


@router.post("/ai/langchain-chat/stream")
async def ai_langchain_chat_stream(req: AiChatRequest):
    if req.provider != "gemini":
        raise HTTPException(
            status_code=400,
            detail="LangChain stream endpoint only supports provider='gemini'"
        )

    if req.is_first:
        async def update_title_async():
            try:
                title = await summarize_title_to_15_chars(req.question)
                if title:
                    await update_chat_session_title(req.session_id, title)
            except Exception as e:
                print(f"[langchain_title_async] error: {e}")

        asyncio.create_task(update_title_async())

    async def text_stream():
        async for chunk in stream_langchain_gemini(req.question, req.session_id):
            yield chunk

    return StreamingResponse(wrap_sse_stream(text_stream()), media_type="text/event-stream")


@router.post("/ai/langchain-rag/stream")
async def ai_langchain_rag_stream(req: AiChatRequest):
    """
    RAG + LangChain + Gemini 스트리밍 엔드포인트.
    """
    if req.provider != "gemini":
        raise HTTPException(
            status_code=400,
            detail="LangChain RAG endpoint only supports provider='gemini'",
        )

    if req.is_first:
        async def update_title_async():
            try:
                title = await summarize_title_to_15_chars(req.question)
                if title:
                    await update_chat_session_title(req.session_id, title)
            except Exception as e:
                print(f"[langchain_title_async] error: {e}")

        asyncio.create_task(update_title_async())

    async def text_stream():
        async for chunk in stream_langchain_rag(
                req.question,
                req.session_id,
        ):
            yield chunk

    return StreamingResponse(
        wrap_sse_stream(text_stream()),
        media_type="text/event-stream",
    )

@router.post("/ai/langchain-rag/stream-v2")
async def ai_langchain_rag_stream_v2(req: AiChatRequest):
    """
    RAG + LangChain + Gemini + JSON SSE 버전.
    - 내부에는 generate_gemini_rag_stream_internal + wrap_json_sse_stream 사용
    - 응답 형식: data: {"type": "...", ...}
    """
    if req.provider != "gemini":
        raise HTTPException(
            status_code=400,
            detail="LangChain RAG endpoint only supports provider='gemini'",
        )

    return StreamingResponse(
        wrap_json_sse_stream(create_gemini_rag_sse_generator(req)),
        media_type="text/event-stream",
    )