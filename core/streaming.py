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
