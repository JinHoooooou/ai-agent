from typing import AsyncGenerator

from core.llm.gemini_client import ask_gemini, stream_gemini
from core.llm.ollama_client import ask_ollama, stream_ollama


async def ask_llm(provider: str, question: str, session_id: str) -> str:
    if provider == "ollama":
        return await ask_ollama(question, session_id)
    elif provider == "gemini":
        return await ask_gemini(question, session_id)
    else:
        raise ValueError(f"Unsupported Provider: {provider}")


async def stream_llm(provider: str, question: str, session_id: str) -> AsyncGenerator[str, None]:
    if provider == "ollama":
        async for chunk in stream_ollama(question, session_id):
            yield chunk
    elif provider == "gemini":
        async for chunk in stream_gemini(question, session_id):
            yield chunk
    else:
        raise ValueError(f"Unsupported Provider: {provider}")
