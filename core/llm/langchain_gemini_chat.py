from typing import AsyncGenerator, List

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI
from starlette.concurrency import run_in_threadpool

from core.config import GEMINI_MODEL, GEMINI_API_KEY
from core.repository.chat_repository import get_history, add_message

llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    temperature=0.3,
    google_api_key=GEMINI_API_KEY
)

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "당신은 친절한 한국어 AI 비서이자 백엔드/AI 코치입니다." "질문에 대해 가능한 한 명확하고 간결하게 답변하세요."),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}"),
    ]
)

chain = prompt | llm


async def build_history_messages(session_id: str) -> List[BaseMessage]:
    """
    DB에서 해당 세션의 과거 대화를 불러와 LangChain 메시지 (HumanMessage/AIMessage) 리스트로 변환
    """
    rows = await get_history(session_id)
    messages: List[BaseMessage] = []

    for row in rows:
        role = row["role"]
        content = row["content"]

        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role in ("assistant", "ai"):
            messages.append(AIMessage(content=content))

    return messages


async def ask_langchain_gemini(question: str, session_id: str) -> str:
    """
    FastAPI 엔드포인트에서 호출할 LangChain 기반 Gemini 챗 함수
    """
    history_messages = await build_history_messages(session_id)

    inputs = {
        "input": question,
        "history": history_messages,
    }

    result = await run_in_threadpool(chain.invoke, inputs)

    try:
        answer_text = result.content
    except AttributeError:
        answer_text = str(result)

    await add_message(session_id, "user", question)
    await add_message(session_id, "assistant", answer_text)

    return answer_text


async def stream_langchain_gemini(question: str, session_id: str) -> AsyncGenerator[str, None]:
    """
    LangChain 그래프에서 나온 테스트를 한 chunk씩 yield
    """
    history_messages = await build_history_messages(session_id)

    inputs = {
        "input": question,
        "history": history_messages,
    }
    full_answer = ""

    async for chunk in chain.astream(inputs):
        text = getattr(chunk, "content", None)

        if text is None:
            if isinstance(chunk, dict):
                text = (
                        str(chunk.get("content")) or str(chunk.get("answer")) or ""
                )
            else:
                text = str(chunk)

        if not text:
            continue

        full_answer += text
        yield text

    if full_answer:
        await add_message(session_id, "user", question)
        await add_message(session_id, "assistant", full_answer)
