from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    reply: str


class AiChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


class AiChatResponse(BaseModel):
    answer: str
