from fastapi import APIRouter, HTTPException
from starlette.responses import StreamingResponse

from core.config import OPENAI_MODEL
from core.llm_client import client
from core.ollama_client import ask_ollama, stream_ollama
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
        answer = await ask_ollama(req.question)
        return AiChatResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/local-chat/stream")
async def ai_local_chat_stream(req: AiChatRequest):
    async def event_generator():
        try:
            async for chunk in stream_ollama(req.question):
                yield f"data: {chunk}\n\n"
            yield "event: done\ndata: [DONE]\n\n"
        except Exception as e:
            error_message = str(e).replace("\n", "")  # 개행문자 제거
            yield f"event: error\ndata: {error_message}\n\n"

    # media_type을 'text/event-stream'으로 변경합니다.
    return StreamingResponse(event_generator(), media_type="text/event-stream")
