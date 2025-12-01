from typing import List, Dict

from google import genai

from core.chat_repository import get_history, add_message
from core.config import GEMINI_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = "당신은 친절한 한국어 AI 비서입니다."


async def build_messages(question: str, session_id: str) -> List[Dict[str, str]]:
    history = await get_history(session_id)

    messages: List[Dict[str, str]] = [{
        "role": "user",
        "content": SYSTEM_PROMPT
    }]

    for msg in history:
        messages.append(msg)

    messages.append(
        {
            "role": "user",
            "content": question
        }
    )

    return messages


# 단순 텍스트 메시지 ask
async def ask_gemini(question: str, session_id: str) -> str:
    messages = await build_messages(question, session_id)

    contents = [
        {
            "role": m["role"],
            "parts": [
                {
                    "text": m["content"]
                }
            ]
        }
        for m in messages
    ]
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
    )

    answer = response.text

    await add_message(session_id, "user", question)
    await add_message(session_id, "assistant", answer)

    return answer

# 스트리밍 방식
async def stream_gemini(question:str, session_id: str):
    messages = await build_messages(question, session_id)

    contents = [
        {
            "role": m["role"],
            "parts": [
                {
                    "text": m["content"]
                }
            ]
        }
        for m in messages
    ]

    full_answer = ""

    for chunk in client.models.generate_content_stream(
        model=GEMINI_MODEL,
        contents=contents
    ):
        text = getattr(chunk, "text", "") or ""
        if not text:
            continue

        full_answer += text
        yield text

    if full_answer:
        await add_message(session_id, "user", question)
        await add_message(session_id, "assistant", full_answer)