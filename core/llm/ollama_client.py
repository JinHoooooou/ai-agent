import json

import httpx

from core.repository.chat_repository import get_history, add_message

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3.2"

SYSTEM_PROMPT = "당신은 친절한 한국어 AI 비서입니다."


async def build_messages(question: str, session_id: str):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    history = await get_history(session_id)
    messages.extend(history)

    messages.append({"role": "user", "content": question})

    return messages


async def ask_ollama(question: str, session_id: str) -> str:
    messages = await build_messages(question, session_id)

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
            },
        )
        response.raise_for_status()
        data = response.json()
        answer = data["message"]["content"]

        await add_message(session_id, "user", question)
        await add_message(session_id, "assistant", answer)

        return answer


async def stream_ollama(question: str, session_id: str):
    messages = await build_messages(question, session_id)

    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream(
                "POST",
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": messages,
                    "stream": True,
                },
        ) as resp:
            resp.raise_for_status()

            full_answer = ""

            async for line in resp.aiter_lines():
                if not line:
                    continue

                data = json.loads(line)

                if data.get("done"):
                    break

                content = data.get("message", {}).get("content", "")
                if content:
                    full_answer += content
                    yield content

            if full_answer:
                await add_message(session_id, "user", question)
                await add_message(session_id, "assistant", full_answer)
