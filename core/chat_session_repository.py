from typing import List, Dict, Optional
from sqlalchemy import select, delete

from core.db import AsyncSessionLocal
from models.chat_history import ChatHistory
from models.chat_session import ChatSession


async def get_or_create_session(session_id: str) -> ChatSession:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ChatSession).where(ChatSession.session_id == session_id)
        )
        entity: Optional[ChatSession] = result.scalar_one_or_none()

        if entity is None:
            entity = ChatSession(session_id=session_id)
            session.add(entity)
            await  session.commit()
            await session.refresh(entity)
        return entity


async def update_chat_session_title(session_id: str, title: str) -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ChatSession).where(ChatSession.session_id == session_id)
        )
        entity: Optional[ChatSession] = result.scalar_one_or_none()

        if entity is None:
            entity = ChatSession(session_id=session_id, title=title)
            session.add(entity)
        else:
            entity.title = title

        await session.commit()
