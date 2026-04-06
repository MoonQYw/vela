"""Builder Publish API — submit/review/approve agent publishing."""

import uuid
from datetime import datetime

from pydantic import BaseModel
from sqlmodel import select

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.publish import PublishRequest
from app.models.agent import Agent


class PublishSubmit(BaseModel):
    agent_id: str
    agent_version: int


class PublishReview(BaseModel):
    status: str  # "approved" | "rejected"
    comment: str | None = None


@router.get("/publish/requests")
async def list_requests(user: CurrentUser, session: DBSession):
    items = (await session.execute(
        select(PublishRequest).where(PublishRequest.tenant_id == user.tenant_id)
    )).scalars().all()
    return [
        {"id": str(r.id), "agent_id": str(r.agent_id), "agent_version": r.agent_version,
         "status": r.status, "submitted_at": r.submitted_at.isoformat()}
        for r in items
    ]


@router.post("/publish/submit")
async def submit_publish(body: PublishSubmit, user: CurrentUser, session: DBSession):
    pr = PublishRequest(
        tenant_id=user.tenant_id, agent_id=uuid.UUID(body.agent_id),
        agent_version=body.agent_version, submitted_by=user.id,
    )
    session.add(pr)
    await session.commit()
    return {"id": str(pr.id), "status": "pending"}


@router.post("/publish/requests/{req_id}/review")
async def review_publish(req_id: str, body: PublishReview, user: CurrentUser, session: DBSession):
    pr = (await session.execute(
        select(PublishRequest).where(PublishRequest.id == uuid.UUID(req_id))
    )).scalar_one_or_none()
    if not pr:
        return {"error": "Not found"}

    pr.status = body.status
    pr.review_comment = body.comment
    pr.reviewed_by = user.id
    pr.reviewed_at = datetime.utcnow()
    session.add(pr)

    if body.status == "approved":
        agent = (await session.execute(select(Agent).where(Agent.id == pr.agent_id))).scalar_one_or_none()
        if agent:
            agent.status = "published"
            agent.published_version = pr.agent_version
            session.add(agent)

    await session.commit()
    return {"status": pr.status}
