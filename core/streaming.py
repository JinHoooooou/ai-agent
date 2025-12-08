import json
from typing import AsyncGenerator


async def wrap_sse_stream(text_stream: AsyncGenerator[str, None]):
    """
    LLM에서 오는 text chunk 스트림을 SSE 포맷으로 감싸는 공통 헬퍼.
    """
    try:
        async for chunk in text_stream:
            yield f"data: {chunk}\n\n"
        yield "event: done\ndata: [DONE]\n\n"
    except Exception as e:
        error_message = str(e).replace("\n", "")
        yield f"event: error\ndata: {error_message}\n\n"


async def wrap_json_sse_stream(event_stream: AsyncGenerator[dict, None]):
    """
    dict 형태의 이벤트 스트림을 SSE 포맷(JSON)으로 ㄱ마싸는 헬퍼
    """
    try:
        async for event in event_stream:
            # event는 {"type": "...", ...} 형태의 dict
            yield "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"

        done_event = {"type": "done"}
        yield "data: " + json.dumps(done_event, ensure_ascii=False) + "\n\n"
    except Exception as e:
        error_event = {
            "type": "error",
            "error": str(e)
        }
        yield "data: " + json.dumps(error_event, ensure_ascii=False) + "\n\n"
        yield "data: " + json.dumps({"type": "done"}, ensure_ascii=False) + "\n\n"
