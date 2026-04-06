"""Consumer Feedback API — thumbs up/down on messages."""

import uuid

from pydantic import BaseModel
from sqlmodel import select

from app.api.consumer import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.conversation import Message


class FeedbackRequest(BaseModel):
    message_id: str
    feedback: str  # "positive" | "negative"
    comment: str | None = None


@router.post("/feedback")
async def submit_feedback(body: FeedbackRequest, user: CurrentUser, session: DBSession):
    msg_id = uuid.UUID(body.message_id)
    stmt = select(Message).where(Message.id == msg_id)
    result = await session.execute(stmt)
    message = result.scalar_one_or_none()

    if not message:
        return {"error": "Message not found"}

    message.feedback = body.feedback
    message.feedback_comment = body.comment
    session.add(message)
    await session.commit()

    return {"status": "ok"}
