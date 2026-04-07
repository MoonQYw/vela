"""Agent Router — resolve which published Agent to use for a consumer chat session.

Priority:
1. Explicit agent_id from frontend
2. Single published agent → use it directly
3. Multiple published agents → LLM intent routing based on name/description
4. Fallback → tenant default_agent_id from settings
5. Last resort → most recently updated published agent
"""

from __future__ import annotations

import json
import uuid

from loguru import logger
from sqlmodel import select, col

from app.models.agent import Agent
from app.models.tenant import Tenant
from app.core.llm_gateway.gateway import llm_complete

ROUTER_SYSTEM_PROMPT = (
    "你是一个意图路由器。根据用户的问题，从候选 Agent 列表中选出最匹配的一个。\n"
    "只返回被选中 Agent 的 id，不要返回任何其他内容。\n"
    "如果没有明确匹配的，返回 none。"
)


def _build_candidates_text(agents: list[Agent]) -> str:
    lines = []
    for a in agents:
        desc = a.description or "无描述"
        lines.append(f"- id: {a.id}  名称: {a.name}  描述: {desc}")
    return "\n".join(lines)


async def resolve_agent(
    session,
    tenant_id: uuid.UUID,
    user_query: str,
    explicit_agent_id: str | None = None,
) -> Agent | None:
    # 1) Explicit
    if explicit_agent_id:
        result = await session.execute(
            select(Agent).where(Agent.id == uuid.UUID(explicit_agent_id))
        )
        return result.scalar_one_or_none()

    # 2) All published agents for tenant
    result = await session.execute(
        select(Agent)
        .where(Agent.tenant_id == tenant_id, Agent.status == "published")
        .order_by(col(Agent.updated_at).desc())
    )
    published: list[Agent] = list(result.scalars().all())

    if not published:
        return None

    if len(published) == 1:
        return published[0]

    # 3) LLM intent routing
    agent_map = {str(a.id): a for a in published}
    candidates_text = _build_candidates_text(published)

    try:
        resp = await llm_complete(
            messages=[
                {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"候选 Agent 列表:\n{candidates_text}\n\n"
                        f"用户问题: {user_query}\n\n"
                        "请返回最匹配的 Agent id:"
                    ),
                },
            ],
            temperature=0,
            max_tokens=100,
        )
        chosen_id = resp.get("content", "").strip()
        if chosen_id in agent_map:
            logger.info(f"Agent router matched: {chosen_id}")
            return agent_map[chosen_id]
    except Exception as e:
        logger.warning(f"Agent router LLM call failed, falling back: {e}")

    # 4) Fallback: tenant default
    tenant = (await session.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )).scalar_one_or_none()
    if tenant:
        default_id = tenant.settings.get("default_agent_id")
        if default_id and default_id in agent_map:
            logger.info(f"Using tenant default agent: {default_id}")
            return agent_map[default_id]

    # 5) Last resort: most recently updated
    logger.info(f"Using most recent published agent: {published[0].id}")
    return published[0]
