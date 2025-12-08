from typing import Dict, AsyncGenerator

from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableWithMessageHistory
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

app = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history"
)


async def ask_langchain_gemini(question: str, session_id: str) -> str:
    """
    FastAPI 엔드포인트에서 호출할 LangChain 기반 Gemini 챗 함수
    """
    inputs = {
        "input": question,
    }

    result = await run_in_threadpool(app.invoke, inputs, {"configurable": {"session_id": session_id}}, )

    return getattr(result, "content", str(result))


async def stream_langchain_gemini(question: str, session_id: str) -> AsyncGenerator[str, None]:
    """
    LangChain 그래프에서 나온 테스트를 한 chunk씩 yield
    """
    inputs = {
        "input": question,
    }

    async for chunk in app.astream(inputs, {"configurable": {"session_id": session_id}}, ):
        text = getattr(chunk, "content", None)

        if not text:
            continue

        yield text
