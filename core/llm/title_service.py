from google import genai

from core.config import GEMINI_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)


async def summarize_title_to_15_chars(prompt: str) -> str:
    system_instruction = (
        "다음 사용자의 질문 내용을 한 줄의 대화 제목으로 요약해줘."
        "최대 15자 이내의 한국어로 작성하고, 불필요한 따옴표는 붙이지 마."
    )

    contents = [
        {"role": "user", "parts": [{"text": system_instruction}]},
        {"role": "user", "parts": [{"text": prompt}]}
    ]

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
    )

    title = (response.text or "").strip()
    if len(title) > 15:
        title = title[:15]

    return title
