from typing import Optional, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    reply: str


class AiChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(
        "default",
        min_length=1,
        max_length=100,
        description="대화 세션 ID (같은 ID면 히스토리 공유)",
    )
    is_first: bool = Field(
        False,
        description="이 세션의 첫 대화인지 여부 (제목 생성용 플래그)",
    )
    user_id: Optional[str] = Field(
        None,
        description="선택: 사용자 ID (audit 용)",
    )
    provider: Literal["ollama", "gemini"] = Field(
        "gemini",
        description="사용할 LLM Provider"
    )


class AiChatResponse(BaseModel):
    answer: str
