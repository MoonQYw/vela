"""Consumer History API — conversations and messages."""

import uuid

from pydantic import BaseModel
from sqlmodel import select, col
from sqlalchemy import func

from app.api.consumer import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.conversation import Conversation, Message


@router.get("/conversations")
async def list_conversations(
    user: CurrentUser,
    session: DBSession,
    page: int = 1,
    page_size: int = 20,
):
    offset = (page - 1) * page_size
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(col(Conversation.created_at).desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await session.execute(stmt)
    conversations = result.scalars().all()

    count_stmt = select(func.count()).select_from(Conversation).where(Conversation.user_id == user.id)
    total = (await session.execute(count_stmt)).scalar() or 0

    return {
        "items": [
            {
                "id": str(c.id),
                "title": c.title,
                "agent_id": str(c.agent_id) if c.agent_id else None,
                "created_at": c.created_at.isoformat(),
            }
            for c in conversations
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/conversations/{conversation_id}/messages")
async def list_messages(
    conversation_id: str,
    user: CurrentUser,
    session: DBSession,
):
    conv_id = uuid.UUID(conversation_id)
    # Verify ownership
    conv = await session.execute(
        select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user.id)
    )
    if not conv.scalar_one_or_none():
        return {"error": "Conversation not found"}

    stmt = (
        select(Message)
        .where(Message.conversation_id == conv_id)
        .order_by(Message.created_at)
    )
    result = await session.execute(stmt)
    messages = result.scalars().all()

    return [
        {
            "id": str(m.id),
            "role": m.role,
            "content": m.content,
            "canonical_text": m.canonical_text,
            "generated_sql": m.generated_sql,
            "query_result": m.query_result,
            "chart_config": m.chart_config,
            "feedback": m.feedback,
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]
