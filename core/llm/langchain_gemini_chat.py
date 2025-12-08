from typing import Dict, AsyncGenerator

from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI
from starlette.concurrency import run_in_threadpool

from core.config import GEMINI_MODEL, GEMINI_API_KEY

llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    temperature=0.3,
    google_api_key=GEMINI_API_KEY
)

_SESSION_STORE: Dict[str, ChatMessageHistory] = {}


def get_session_history(session_id: str) -> ChatMessageHistory:
    history = _SESSION_STORE.get(session_id)
    if history is None:
        history = ChatMessageHistory()
        _SESSION_STORE[session_id] = history
    return history


prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "당신은 친절한 한국어 AI 비서이자 백엔드/AI 코치입니다." "질문에 대해 가능한 한 명확하고 간결하게 답변하세요."),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}"),
    ]
)

chain = prompt | llm


async def ask_langchain_gemini(question: str, session_id: str) -> str:
    """
    FastAPI 엔드포인트에서 호출할 LangChain 기반 Gemini 챗 함수
    """
    history = get_session_history(session_id)
    inputs = {
        "history": history.messages,
        "input": question,
    }

    result = await run_in_threadpool(chain.invoke, inputs)

    try:
        answer_text = result.content
    except AttributeError:
        answer_text = str(result)

    history.add_user_message(question)
    history.add_ai_message(answer_text)

    return answer_text


async def stream_langchain_gemini(question: str, session_id: str) -> AsyncGenerator[str, None]:
    """
    LangChain 그래프에서 나온 테스트를 한 chunk씩 yield
    """
    history = get_session_history(session_id)
    inputs = {
        "history": history.messages,
        "input": question,
    }

    full_answer = ""

    async for chunk in chain.astream(inputs):
        text = getattr(chunk, "content", None)

        if text is None:
            if isinstance(chunk, dict):
                text = (
                        str(chunk.get("content"))
                        or str(chunk.get("answer"))
                        or ""
                )
            else:
                text = str(chunk)

        if not text:
            continue

        full_answer += text

        yield text

    if full_answer:
        history.add_user_message(question)
        history.add_ai_message(full_answer)
