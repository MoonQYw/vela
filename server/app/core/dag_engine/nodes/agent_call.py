"""Agent call node — invoke another agent as a sub-workflow step."""

from __future__ import annotations

import uuid
from typing import Any

from loguru import logger


async def handle_agent_call(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    """Execute another agent's NL2SQL pipeline and return its results.

    Config:
        agent_id: UUID of the target agent to invoke
    Inputs:
        query: the user query to pass to the sub-agent
    Context:
        db_session, tenant_id, user_id (propagated from parent execution)
    """
    target_agent_id = config.get("agent_id")
    query = inputs.get("query", "")

    if not target_agent_id:
        return {"error": "agent_call node missing agent_id in config", "summary": ""}

    if not query:
        return {"error": "agent_call node missing query input", "summary": ""}

    db_session = context.get("db_session")
    tenant_id = context.get("tenant_id")
    user_id = context.get("user_id")

    if not db_session or not tenant_id:
        logger.warning("agent_call node missing db_session or tenant_id in context")
        return {"error": "Missing execution context", "summary": ""}

    try:
        from sqlmodel import select
        from app.models.agent import Agent
        from app.models.semantic import SemanticModel
        from app.models.datasource import Datasource
        from app.core.nl2sql.pipeline import run_nl2sql_pipeline

        tid = uuid.UUID(str(tenant_id)) if not isinstance(tenant_id, uuid.UUID) else tenant_id
        uid = uuid.UUID(str(user_id)) if user_id and not isinstance(user_id, uuid.UUID) else (user_id or tid)

        agent = (await db_session.execute(
            select(Agent).where(Agent.id == uuid.UUID(str(target_agent_id)))
        )).scalar_one_or_none()

        if not agent:
            return {"error": f"Target agent {target_agent_id} not found", "summary": ""}

        semantic_model_json: dict = {}
        datasource_url = ""
        sm_id = (agent.workflow_json or {}).get("global_variables", {}).get("semantic_model_id")
        if sm_id:
            sm = (await db_session.execute(
                select(SemanticModel).where(SemanticModel.id == uuid.UUID(sm_id))
            )).scalar_one_or_none()
            if sm:
                semantic_model_json = sm.model_json
                ds = (await db_session.execute(
                    select(Datasource).where(Datasource.id == sm.datasource_id)
                )).scalar_one_or_none()
                if ds:
                    datasource_url = ds.connection_config.get("url", "")

        if not semantic_model_json:
            sm = (await db_session.execute(
                select(SemanticModel).where(SemanticModel.tenant_id == tid).limit(1)
            )).scalar_one_or_none()
            if sm:
                semantic_model_json = sm.model_json
                ds = (await db_session.execute(
                    select(Datasource).where(Datasource.id == sm.datasource_id)
                )).scalar_one_or_none()
                if ds:
                    datasource_url = ds.connection_config.get("url", "")

        result: dict[str, Any] = {"summary": "", "sql": "", "columns": [], "rows": [], "row_count": 0}

        async for event in run_nl2sql_pipeline(
            query,
            session=db_session,
            tenant_id=tid,
            user_id=uid,
            semantic_model_json=semantic_model_json,
            datasource_url=datasource_url,
        ):
            event_type = event.get("event")
            if event_type == "sql":
                result["sql"] = event.get("data", "")
            elif event_type == "query_result":
                data = event.get("data", {})
                result["columns"] = data.get("columns", [])
                result["rows"] = data.get("rows", [])
                result["row_count"] = data.get("row_count", 0)
            elif event_type == "summary":
                result["summary"] = event.get("data", "")
            elif event_type == "error":
                result["error"] = event.get("message", "Sub-agent execution failed")

        logger.info(f"agent_call completed: target={target_agent_id}, rows={result['row_count']}")
        return result

    except Exception as e:
        logger.error(f"agent_call node error: {e}")
        return {"error": str(e), "summary": ""}
