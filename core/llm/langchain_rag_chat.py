from typing import List, AsyncGenerator

from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from core.config import GEMINI_MODEL, GEMINI_API_KEY
from core.repository.chat_repository import add_message

llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    temperature=0.3,
    google_api_key=GEMINI_API_KEY,
)


def load_docs() -> List:
    loader = TextLoader("./data/backend_tips.md", encoding="utf-8")
    docs = loader.load()

    spliter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
    split_docs = spliter.split_documents(docs)

    return split_docs


def create_retriever():
    docs = load_docs()

    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/text-embedding-004",
        google_api_key=GEMINI_API_KEY
    )

    vectordb = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        collection_name="backend_tips",
    )

    retriever_in = vectordb.as_retriever(
        search_kwargs={"k": 3},
    )

    return retriever_in


retriever = create_retriever()

rag_prompt = ChatPromptTemplate.from_template(
    """
    당신은 친절한 한국어 AI 백엔드/AI 코치입니다.
    아래의 참고 자료(context)를 우선적으로 사용하여 질문에 답변하세요.
    참고 자료에 없는 내용은 아는 범위 내에서만 설명하고,
    모르면 모른다고 말해도 괜찮습니다.
    
    [참고 자료]
    {context}
    
    [질문]
    {question}
    """
)


def format_docs(docs) -> str:
    return "\n\n".join(d.page_content for d in docs)


rag_chain = (
        {
            "context": retriever | format_docs,
            "question": RunnablePassthrough(),
        }
        | rag_prompt
        | llm
)


async def stream_langchain_rag(question: str, session_id: str) -> AsyncGenerator[str, None]:
    """
    RAG 기반 스트리밍 함수
      - 질문을 문서에 대해 검색한 후
      - Gemini LLM으로 답변을 생성하면서 스트리밍으로 텍스트를 yield
      - 마지막에 full_answer를 DB에 저장
    """
    full_answer = ""

    async for chunk in rag_chain.astream(question):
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
