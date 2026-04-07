"""Consumer Chat API — POST /api/consumer/chat (SSE streaming).

All agents use the same unified NL2SQL pipeline. Agent-specific capabilities
(knowledge retrieval, sub-agent calls) are handled via DAG workflow nodes.
"""

import json
import uuid

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlmodel import select, col

from app.api.consumer import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.conversation import Conversation, Message
from app.models.agent import Agent
from app.models.semantic import SemanticModel
from app.models.datasource import Datasource
from app.core.nl2sql.pipeline import run_nl2sql_pipeline
from app.core.permission.abac import evaluate_abac_policies
from app.core.agent_router import resolve_agent
from app.middleware.input_guardrail import check_input_safety
from app.middleware.rate_limit import check_rate_limit
from app.middleware.audit_metering import log_audit


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    agent_id: str | None = None
    canonical_text: dict | None = None


async def _load_semantic_context(
    session, agent: Agent | None, tenant_id: uuid.UUID,
) -> tuple[dict, str]:
    """Load semantic model JSON and datasource URL from an agent or tenant fallback."""
    semantic_model_json: dict = {}
    datasource_url = ""

    if agent:
        sm_id = agent.workflow_json.get("global_variables", {}).get("semantic_model_id")
        if sm_id:
            sm = (await session.execute(
                select(SemanticModel).where(SemanticModel.id == uuid.UUID(sm_id))
            )).scalar_one_or_none()
            if sm:
                semantic_model_json = sm.model_json
                ds = (await session.execute(
                    select(Datasource).where(Datasource.id == sm.datasource_id)
                )).scalar_one_or_none()
                if ds:
                    datasource_url = ds.connection_config.get("url", "")

    if not semantic_model_json:
        sm = (await session.execute(
            select(SemanticModel).where(SemanticModel.tenant_id == tenant_id).limit(1)
        )).scalar_one_or_none()
        if sm:
            semantic_model_json = sm.model_json
            ds = (await session.execute(
                select(Datasource).where(Datasource.id == sm.datasource_id)
            )).scalar_one_or_none()
            if ds:
                datasource_url = ds.connection_config.get("url", "")

    return semantic_model_json, datasource_url


@router.post("/chat")
async def chat(body: ChatRequest, user: CurrentUser, session: DBSession):
    if not check_rate_limit(str(user.id)):
        raise HTTPException(status_code=429, detail="请求过于频繁，请稍后重试")

    safe, reason = check_input_safety(body.message)
    if not safe:
        raise HTTPException(status_code=400, detail=f"输入安全检查失败: {reason}")

    # Get or create conversation
    if body.conversation_id:
        conv_id = uuid.UUID(body.conversation_id)
        conversation = (await session.execute(
            select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user.id)
        )).scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        agent = await resolve_agent(session, user.tenant_id, body.message, body.agent_id)
        conversation = Conversation(
            tenant_id=user.tenant_id, user_id=user.id,
            agent_id=agent.id if agent else None, title=body.message[:50],
        )
        session.add(conversation)
        await session.flush()

    user_msg = Message(conversation_id=conversation.id, role="user", content=body.message)
    session.add(user_msg)
    await session.flush()

    # Load conversation history
    history_rows = (await session.execute(
        select(Message).where(Message.conversation_id == conversation.id)
        .order_by(col(Message.created_at).desc()).limit(12)
    )).scalars().all()
    history = [
        {"role": m.role, "content": m.content}
        for m in reversed(history_rows) if m.content
    ][:-1]

    # Load agent and semantic context
    exec_agent: Agent | None = None
    if conversation.agent_id:
        exec_agent = (await session.execute(
            select(Agent).where(Agent.id == conversation.agent_id)
        )).scalar_one_or_none()

    semantic_model_json, datasource_url = await _load_semantic_context(
        session, exec_agent, user.tenant_id,
    )

    row_filters, column_masks = await evaluate_abac_policies(session, user)

    async def stream():
        full_sql = ""
        full_result = {}
        canonical = {}
        summary = ""
        chart_config = None

        async for event in run_nl2sql_pipeline(
            body.message,
            session=session,
            tenant_id=user.tenant_id,
            user_id=user.id,
            semantic_model_json=semantic_model_json,
            datasource_url=datasource_url,
            history=history if history else None,
            row_filters=row_filters,
            column_masks=column_masks,
            canonical_override=body.canonical_text,
        ):
            event_type = event.get("event", "message")
            data = json.dumps(event, ensure_ascii=False, default=str)
            yield f"event: {event_type}\ndata: {data}\n\n"

            if event_type == "sql":
                full_sql = event.get("data", "")
            elif event_type == "query_result":
                full_result = event.get("data", {})
            elif event_type == "canonical_text":
                canonical = event.get("data", {})
            elif event_type == "summary":
                summary = event.get("data", "")
            elif event_type == "chart_config":
                chart_config = event.get("data")

        assistant_msg = Message(
            conversation_id=conversation.id, role="assistant",
            content=summary or "查询完成",
            canonical_text=canonical or None,
            generated_sql=full_sql or None,
            query_result=full_result or None,
            chart_config=chart_config,
        )
        session.add(assistant_msg)

        await log_audit(
            session, tenant_id=user.tenant_id, user_id=user.id,
            action="chat_query", resource_type="conversation",
            resource_id=conversation.id,
            detail={"query": body.message, "sql": full_sql[:500] if full_sql else None},
        )

        await session.commit()
        yield f"event: conversation\ndata: {json.dumps({'conversation_id': str(conversation.id)})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.post("/chat/{conversation_id}/feedback")
async def submit_feedback(
    conversation_id: str,
    body: dict,
    user: CurrentUser,
    session: DBSession,
):
    """Submit feedback on the last assistant message."""
    msg_stmt = (
        select(Message)
        .where(
            Message.conversation_id == uuid.UUID(conversation_id),
            Message.role == "assistant",
        )
        .order_by(col(Message.created_at).desc())
        .limit(1)
    )
    msg = (await session.execute(msg_stmt)).scalar_one_or_none()
    if not msg:
        raise HTTPException(status_code=404, detail="No assistant message found")

    msg.feedback = body.get("feedback", "")
    msg.feedback_comment = body.get("comment", "")
    session.add(msg)
    await session.commit()
    return {"status": "ok"}


@router.get("/suggestions")
async def get_suggestions(user: CurrentUser, session: DBSession):
    """Generate suggested questions based on the tenant's semantic model."""
    sm_result = await session.execute(
        select(SemanticModel).where(SemanticModel.tenant_id == user.tenant_id).limit(1)
    )
    sm = sm_result.scalar_one_or_none()
    if not sm or not sm.model_json:
        return {"suggestions": ["上个月的总营收是多少？", "各区域的销售额对比", "本周新增用户数"]}

    from app.core.semantic_engine.engine import SemanticEngine
    engine = SemanticEngine(sm.model_json)
    suggestions = []

    for metric in engine.model.metrics[:5]:
        display = metric.display_name or metric.name
        suggestions.append(f"查看{display}的趋势")
        if engine.model.models:
            first_model = engine.model.models[0]
            dims = [c.name for c in first_model.columns if c.type in ("string", "varchar")]
            if dims:
                suggestions.append(f"按{dims[0]}维度查看{display}")

    if not suggestions:
        suggestions = ["上个月的总营收是多少？", "各区域的销售额对比", "本周新增用户数"]

    return {"suggestions": suggestions[:8]}
