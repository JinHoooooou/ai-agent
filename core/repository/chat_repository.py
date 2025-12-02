from typing import List, Dict
from sqlalchemy import select, delete

from core.db import AsyncSessionLocal
from models.chat_history import ChatHistory


async def get_history(session_id: str) -> List[Dict[str, str]]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ChatHistory)
            .where(ChatHistory.session_id == session_id)
            .order_by(ChatHistory.id.asc())
        )
        rows = result.scalars().all()
        return [{"role": r.role, "content": r.content} for r in rows]


async def add_message(session_id: str, role: str, content: str) -> None:
    async with AsyncSessionLocal() as session:
        entity = ChatHistory(
            session_id=session_id,
            role=role,
            content=content,
        )
        session.add(entity)
        await session.commit()


async def clear_history(session_id: str) -> None:
    async with AsyncSessionLocal() as session:
        await session.execute(
            delete(ChatHistory)
            .where(ChatHistory.session_id == session_id)
        )
        await session.commit()
