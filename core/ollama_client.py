import json

import httpx

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3.2"


async def ask_ollama(question: str) -> str:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": "당신은 친절한 한국어 AI 비서입니다."},
                    {"role": "user", "content": question},
                ],
                "stream": False,
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]


async def stream_ollama(question: str):
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream(
                "POST",
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [
                        {"role": "system", "content": "당신은 친절한 한국어 AI 비서입니다."},
                        {"role": "user", "content": question},
                    ],
                    "stream": True,
                },
        ) as resp:
            resp.raise_for_status()

            async for line in resp.aiter_lines():
                if not line:
                    continue

                data = json.loads(line)

                if data.get("done"):
                    break

                content = data.get("message", {}).get("content", "")
                if content:
                    yield content
