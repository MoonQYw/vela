"""Seed default data for development: tenant, admin user, sample datasource, semantic model, agent."""

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlmodel import SQLModel, select

from app.config.settings import settings
from app.core.auth.auth import hash_password
from app.models.tenant import Tenant
from app.models.user import User, Role, UserRole
from app.models.datasource import Datasource
from app.models.semantic import SemanticModel, SemanticModelVersion
from app.models.agent import Agent, AgentVersion
from app.models.prompt import PromptTemplate, PromptVersion

TENANT_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
ADMIN_ID = uuid.UUID("00000000-0000-0000-0000-000000000010")
DS_ID = uuid.UUID("00000000-0000-0000-0000-000000000100")
SM_ID = uuid.UUID("00000000-0000-0000-0000-000000001000")
AGENT_ID = uuid.UUID("00000000-0000-0000-0000-000000010000")

SAMPLE_SEMANTIC_MODEL = {
    "models": [
        {
            "name": "orders",
            "source_table": "public.orders",
            "description": "订单主表",
            "columns": [
                {"name": "order_id", "type": "string", "description": "订单ID", "is_primary_key": True},
                {"name": "customer_id", "type": "string", "description": "客户ID"},
                {"name": "amount", "type": "decimal", "description": "订单金额"},
                {"name": "order_date", "type": "date", "description": "下单日期"},
                {"name": "region", "type": "string", "description": "区域", "enum_values": ["华东", "华南", "华北", "西南"]},
            ],
            "calculated_fields": [
                {"name": "gross_margin", "expression": "amount - cost", "type": "decimal", "description": "毛利"},
            ],
        },
        {
            "name": "customers",
            "source_table": "public.customers",
            "description": "客户表",
            "columns": [
                {"name": "id", "type": "string", "description": "客户ID", "is_primary_key": True},
                {"name": "name", "type": "string", "description": "客户名称"},
                {"name": "city", "type": "string", "description": "城市"},
                {"name": "dept_id", "type": "integer", "description": "部门ID"},
            ],
        },
    ],
    "metrics": [
        {
            "name": "total_revenue",
            "display_name": "总营收",
            "expression": "SUM(orders.amount)",
            "type": "decimal",
            "time_grain": "order_date",
            "synonyms": ["营收", "收入", "revenue", "销售额"],
        },
        {
            "name": "order_count",
            "display_name": "订单数",
            "expression": "COUNT(orders.order_id)",
            "type": "integer",
            "synonyms": ["订单量"],
        },
        {
            "name": "active_customers",
            "display_name": "活跃客户数",
            "expression": "COUNT(DISTINCT orders.customer_id)",
            "type": "integer",
            "filters": ["order_date >= CURRENT_DATE - INTERVAL '30 days'"],
            "synonyms": ["活跃用户", "活跃客户"],
        },
    ],
    "relationships": [
        {
            "name": "orders_to_customers",
            "from": {"model": "orders", "column": "customer_id"},
            "to": {"model": "customers", "column": "id"},
            "type": "many_to_one",
            "join_type": "LEFT JOIN",
        },
    ],
    "dimension_hierarchies": [
        {"name": "time_hierarchy", "levels": ["year", "quarter", "month", "week", "day"], "source_column": "orders.order_date"},
    ],
}

SAMPLE_WORKFLOW = {
    "workflow_id": "wf_default",
    "version": 1,
    "name": "Default NL2SQL Pipeline",
    "global_variables": {"default_model": "deepseek-chat", "semantic_model_id": str(SM_ID)},
    "nodes": [
        {"id": "intent_classify", "type": "llm_call", "config": {"model": "deepseek-chat", "temperature": 0, "max_tokens": 100}, "inputs": {"query": "$user_query"}, "outputs": ["intent", "confidence"]},
        {"id": "canonical_text", "type": "llm_call", "config": {"model": "deepseek-chat", "temperature": 0, "max_tokens": 500}, "inputs": {"query": "$user_query"}, "outputs": ["canonical_text"]},
        {"id": "schema_link", "type": "retrieval", "config": {"retrieval_type": "hybrid", "vector_top_k": 20}, "inputs": {"query": "$user_query"}, "outputs": ["relevant_tables"]},
        {"id": "sql_generate", "type": "llm_call", "config": {"model": "deepseek-chat", "temperature": 0, "max_tokens": 2000}, "inputs": {"query": "$user_query", "schema_context": "$schema_link.relevant_tables"}, "outputs": ["generated_sql"]},
    ],
    "edges": [
        {"from": "intent_classify", "to": "canonical_text", "condition": "intent != 'chitchat'"},
        {"from": "canonical_text", "to": "schema_link"},
        {"from": "schema_link", "to": "sql_generate"},
    ],
}


async def seed_database():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        # Tenant
        existing = (await session.execute(select(Tenant).where(Tenant.id == TENANT_ID))).scalar_one_or_none()
        if not existing:
            session.add(Tenant(id=TENANT_ID, name="Demo Tenant", slug="demo"))

        # Admin Role
        admin_role_id = uuid.UUID("00000000-0000-0000-0000-000000000002")
        existing = (await session.execute(select(Role).where(Role.id == admin_role_id))).scalar_one_or_none()
        if not existing:
            session.add(Role(id=admin_role_id, tenant_id=TENANT_ID, name="super_admin", permissions={"*": True}))

        # Admin User (admin@chatbi.com / admin123)
        existing = (await session.execute(select(User).where(User.id == ADMIN_ID))).scalar_one_or_none()
        if not existing:
            session.add(User(
                id=ADMIN_ID, tenant_id=TENANT_ID, email="admin@chatbi.com",
                name="Admin", password_hash=hash_password("admin123"),
            ))
            session.add(UserRole(user_id=ADMIN_ID, role_id=admin_role_id))

        # Datasource
        existing = (await session.execute(select(Datasource).where(Datasource.id == DS_ID))).scalar_one_or_none()
        if not existing:
            session.add(Datasource(
                id=DS_ID, tenant_id=TENANT_ID, name="Demo Database",
                db_type="postgresql", connection_config={"url": settings.DATABASE_URL},
            ))

        # Semantic Model
        existing = (await session.execute(select(SemanticModel).where(SemanticModel.id == SM_ID))).scalar_one_or_none()
        if not existing:
            session.add(SemanticModel(
                id=SM_ID, tenant_id=TENANT_ID, datasource_id=DS_ID,
                name="Demo Semantic Model", description="示例语义模型",
                model_json=SAMPLE_SEMANTIC_MODEL, created_by=ADMIN_ID,
            ))
            session.add(SemanticModelVersion(
                semantic_model_id=SM_ID, version=1, model_json=SAMPLE_SEMANTIC_MODEL,
                changelog="Initial seed", created_by=ADMIN_ID,
            ))

        # Agent
        existing = (await session.execute(select(Agent).where(Agent.id == AGENT_ID))).scalar_one_or_none()
        if not existing:
            session.add(Agent(
                id=AGENT_ID, tenant_id=TENANT_ID, name="Default NL2SQL Agent",
                description="默认 NL2SQL 对话 Agent",
                workflow_json=SAMPLE_WORKFLOW, created_by=ADMIN_ID,
            ))
            session.add(AgentVersion(
                agent_id=AGENT_ID, version=1, workflow_json=SAMPLE_WORKFLOW,
                changelog="Initial seed", created_by=ADMIN_ID,
            ))

        await session.commit()

    await engine.dispose()
    print("Seed completed successfully!")


if __name__ == "__main__":
    asyncio.run(seed_database())
