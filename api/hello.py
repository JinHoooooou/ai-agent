import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from starlette.responses import StreamingResponse

from core.chat_session_repository import update_chat_session_title
from core.gemini_client import ask_gemini, stream_gemini
from core.ollama_client import ask_ollama, stream_ollama
from core.title_service import summarize_title_to_15_chars
from models.chat import ChatResponse, ChatRequest, AiChatResponse, AiChatRequest

router = APIRouter(prefix="/api")


@router.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}


@router.get("/ping")
async def ping():
    return {"pingpong": True}


@router.post("/echo", response_model=ChatResponse)
async def echo(req: ChatRequest):
    return ChatResponse(reply=f"당신이 보낸 메시지: {req.message}")


@router.post("/ai/local-chat", response_model=AiChatResponse)
async def ai_local_chat(req: AiChatRequest):
    try:
        answer = await ask_ollama(req.question, req.session_id)
        return AiChatResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/local-chat/stream", response_model=AiChatResponse)
async def ai_local_chat_stream(req: AiChatRequest):
    async def event_generator():
        try:
            async for chunk in stream_ollama(req.question, req.session_id):
                yield chunk
        except Exception as e:
            yield f"\n[ERROR] {str(e)}"

    return StreamingResponse(event_generator(), media_type="text/plain; charset=utf-8")


@router.post("/ai/local-chat/stream/sse")
async def ai_local_chat_stream_sse(req: AiChatRequest):
    async def event_generator():
        try:
            async for chunk in stream_ollama(req.question, req.session_id):
                yield f"data: {chunk}\n\n"
            yield "event: done\ndata: [DONE]\n\n"
        except Exception as e:
            error_message = str(e).replace("\n", "")  # 개행문자 제거
            yield f"event: error\ndata: {error_message}\n\n"


@router.post("/ai/gemini-chat", response_model=AiChatResponse)
async def ai_gemini_chat(req: AiChatRequest):
    try:
        answer = await ask_gemini(req.question, req.session_id)
        return AiChatResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/gemini-chat/stream")
async def ai_gemini_chat_stream(req: AiChatRequest):
    workflow_start_time = datetime.now(timezone.utc)
    agent_name = "gemini"

    if req.is_first:
        async def update_title_async():
            try:
                title = await summarize_title_to_15_chars(req.question)
                if title:
                    await update_chat_session_title(req.session_id, title)
            except Exception as e:
                print(f"[update_title_async] error: {e}")

        asyncio.create_task(update_title_async())

    async def event_generator():
        try:
            async for chunk in stream_gemini(req.question, req.session_id):
                yield f"data: {chunk}\n\n"
            yield "event: done\ndata: [DONE]\n\n"
        except Exception as e:
            error_message = str(e).replace("\n", "")
            yield f"event:error\ndata: {error_message}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

# # 공통 스트리밍 로직을 위한 헬퍼 함수
# async def generate_response_stream_internal(request: AskRequest):
#     """
#     내부 스트리밍 제너레이터 - ask/stream
#     yields: 딕셔너리 형태의 청크 데이터
#     """
#     workflow_start_time = datetime.now(timezone.utc)
#     agent_name = get_db_manager().agent_id_to_name.get(request.agentId)
#
#     # agent_run DB 등록 (클라이언트가 conversations 레코드를 미리 생성)
#     agent_run_id = get_db_manager().insert_agent_run(request.employeeId, request.sessionId, agent_name,
#                                                      AgentRunStatus.RUNNING.value, workflow_start_time,
#                                                      request.conversationId)
#
#     # Handle isFirst=true - summarize and update chat session title (비동기 백그라운드 실행)
#     if request.isFirst:
#         async def update_title_async():
#             try:
#                 summarized_title = await get_langchain_providers().summarize_title_to_15_chars(request.prompt,
#                                                                                                agent_run_id,
#                                                                                                request.employeeId)
#                 if summarized_title:
#                     success = get_db_manager().update_chat_session_title(request.sessionId, summarized_title)
#             except Exception as e:
#                 save_log('ERROR', 'update_title_async', str(e))
#
#         # 비동기로 실행 (메인 응답 흐름 차단하지 않음)
#         asyncio.create_task(update_title_async())
