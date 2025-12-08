import asyncio
from datetime import datetime, timezone
from typing import AsyncGenerator

from core.llm.langchain_rag_chat import stream_langchain_rag
from core.llm.title_service import summarize_title_to_15_chars
from core.repository.chat_session_repository import update_chat_session_title
from models.chat import AiChatRequest


async def generate_gemini_rag_stream_internal(req:AiChatRequest) -> AsyncGenerator[dict, None]:
    """
    - is_first이면 제목 비동기 생성
    - 시작 시점/start 이벤트
    - 본문 text chunk 이벤트
    - 마지막 complete 이벤트 (간단한 메타데이터 포함)
    """

    workflow_start_time = datetime.now(timezone.utc)

    if req.is_first:
        async def update_title_async():
            try:
                title = await summarize_title_to_15_chars(req.question)
                if title:
                    await update_chat_session_title(req.session_id, title)
            except Exception as e:
                print(f"[langchain_title_async] error: {e}")

        asyncio.create_task(update_title_async())

    yield {
        "type": "start",
        "provider": req.provider,
        "session_id": req.session_id,
        "workflow_start_time": workflow_start_time.isoformat(),
        "mode": "rag",
    }

    full_answer = ""

    async for chunk in stream_langchain_rag(req.question, req.session_id):
        full_answer += chunk

        yield {
            "type": "text",
            "content": chunk
        }

    total_duration = (datetime.now(timezone.utc) - workflow_start_time).total_seconds()

    yield {
        "type": "complete",
        "full_response": full_answer,
        "total_duration": total_duration,
    }