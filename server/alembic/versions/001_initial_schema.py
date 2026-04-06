"""Initial schema — all 25 tables.

Revision ID: 001
Revises:
Create Date: 2026-04-07
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # ── tenants ──
    op.create_table(
        "tenants",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("slug", sa.String(50), nullable=False, unique=True, index=True),
        sa.Column("settings", JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── users ──
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("name", sa.String(100), nullable=True),
        sa.Column("password_hash", sa.String(255), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("tenant_id", "email"),
    )

    # ── roles ──
    op.create_table(
        "roles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("permissions", JSONB, nullable=False, server_default="{}"),
        sa.UniqueConstraint("tenant_id", "name"),
    )

    # ── user_roles ──
    op.create_table(
        "user_roles",
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("role_id", UUID(as_uuid=True), sa.ForeignKey("roles.id"), primary_key=True),
    )

    # ── data_policies ──
    op.create_table(
        "data_policies",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("rules", JSONB, nullable=False, server_default="{}"),
        sa.Column("semantic_scope", JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── role_policies ──
    op.create_table(
        "role_policies",
        sa.Column("role_id", UUID(as_uuid=True), sa.ForeignKey("roles.id"), primary_key=True),
        sa.Column("policy_id", UUID(as_uuid=True), sa.ForeignKey("data_policies.id"), primary_key=True),
    )

    # ── quotas ──
    op.create_table(
        "quotas",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("role_id", UUID(as_uuid=True), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("quota_type", sa.String(50), nullable=False),
        sa.Column("max_value", sa.Integer, nullable=False),
        sa.Column("period", sa.String(20), nullable=False, server_default="daily"),
        sa.UniqueConstraint("tenant_id", "role_id", "quota_type"),
    )

    # ── quota_usage ──
    op.create_table(
        "quota_usage",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("quota_type", sa.String(50), nullable=False),
        sa.Column("used_value", sa.Integer, nullable=False, server_default="0"),
        sa.Column("period_start", sa.DateTime, nullable=False),
        sa.Column("period_end", sa.DateTime, nullable=False),
        sa.UniqueConstraint("user_id", "quota_type", "period_start"),
    )

    # ── datasources ──
    op.create_table(
        "datasources",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("db_type", sa.String(20), nullable=False),
        sa.Column("connection_config", JSONB, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── table_metadata ──
    op.create_table(
        "table_metadata",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("datasource_id", UUID(as_uuid=True), sa.ForeignKey("datasources.id"), nullable=False, index=True),
        sa.Column("table_name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("description_embedding", sa.Column("description_embedding", sa.LargeBinary).type if False else sa.Text, nullable=True),
        sa.Column("tags", JSONB, nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.execute("ALTER TABLE table_metadata ALTER COLUMN description_embedding TYPE vector(1024) USING NULL")

    # ── column_metadata ──
    op.create_table(
        "column_metadata",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("table_metadata_id", UUID(as_uuid=True), sa.ForeignKey("table_metadata.id"), nullable=False, index=True),
        sa.Column("column_name", sa.String(200), nullable=False),
        sa.Column("data_type", sa.String(50), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("description_embedding", sa.Text, nullable=True),
        sa.Column("enum_values", JSONB, nullable=True),
        sa.Column("is_primary_key", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.execute("ALTER TABLE column_metadata ALTER COLUMN description_embedding TYPE vector(1024) USING NULL")

    # ── table_relations ──
    op.create_table(
        "table_relations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("from_table_id", UUID(as_uuid=True), sa.ForeignKey("table_metadata.id"), nullable=False),
        sa.Column("from_column", sa.String(200), nullable=False),
        sa.Column("to_table_id", UUID(as_uuid=True), sa.ForeignKey("table_metadata.id"), nullable=False),
        sa.Column("to_column", sa.String(200), nullable=False),
        sa.Column("relation_type", sa.String(20), nullable=True),
        sa.Column("join_hint", sa.Text, nullable=True),
    )

    # ── synonyms ──
    op.create_table(
        "synonyms",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("term", sa.String(200), nullable=False),
        sa.Column("synonyms", JSONB, nullable=False),
        sa.Column("target_column_id", UUID(as_uuid=True), sa.ForeignKey("column_metadata.id"), nullable=True),
    )

    # ── agents (before conversations / evaluation_runs) ──
    op.create_table(
        "agents",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("agent_type", sa.String(20), nullable=False, server_default="pipeline"),
        sa.Column("workflow_json", JSONB, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("published_version", sa.Integer, nullable=True),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── agent_versions ──
    op.create_table(
        "agent_versions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", UUID(as_uuid=True), sa.ForeignKey("agents.id"), nullable=False, index=True),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("workflow_json", JSONB, nullable=False),
        sa.Column("changelog", sa.Text, nullable=True),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("agent_id", "version"),
    )

    # ── semantic_models ──
    op.create_table(
        "semantic_models",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("datasource_id", UUID(as_uuid=True), sa.ForeignKey("datasources.id"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("model_json", JSONB, nullable=False),
        sa.Column("current_version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── semantic_model_versions ──
    op.create_table(
        "semantic_model_versions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("semantic_model_id", UUID(as_uuid=True), sa.ForeignKey("semantic_models.id"), nullable=False, index=True),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("model_json", JSONB, nullable=False),
        sa.Column("changelog", sa.Text, nullable=True),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("semantic_model_id", "version"),
    )

    # ── semantic_metrics ──
    op.create_table(
        "semantic_metrics",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("semantic_model_id", UUID(as_uuid=True), sa.ForeignKey("semantic_models.id"), nullable=False, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=True),
        sa.Column("expression", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("description_embedding", sa.Text, nullable=True),
        sa.Column("synonyms", JSONB, nullable=False, server_default="[]"),
        sa.Column("time_grain_column", sa.String(200), nullable=True),
        sa.Column("filters", JSONB, nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.execute("ALTER TABLE semantic_metrics ALTER COLUMN description_embedding TYPE vector(1024) USING NULL")

    # ── semantic_relationships ──
    op.create_table(
        "semantic_relationships",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("semantic_model_id", UUID(as_uuid=True), sa.ForeignKey("semantic_models.id"), nullable=False, index=True),
        sa.Column("name", sa.String(100), nullable=True),
        sa.Column("from_model", sa.String(200), nullable=False),
        sa.Column("from_column", sa.String(200), nullable=False),
        sa.Column("to_model", sa.String(200), nullable=False),
        sa.Column("to_column", sa.String(200), nullable=False),
        sa.Column("relationship_type", sa.String(20), nullable=False),
        sa.Column("join_type", sa.String(20), nullable=False, server_default="LEFT JOIN"),
    )

    # ── semantic_calculated_fields ──
    op.create_table(
        "semantic_calculated_fields",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("semantic_model_id", UUID(as_uuid=True), sa.ForeignKey("semantic_models.id"), nullable=False, index=True),
        sa.Column("model_name", sa.String(200), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("expression", sa.Text, nullable=False),
        sa.Column("type", sa.String(50), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("description_embedding", sa.Text, nullable=True),
    )
    op.execute("ALTER TABLE semantic_calculated_fields ALTER COLUMN description_embedding TYPE vector(1024) USING NULL")

    # ── conversations ──
    op.create_table(
        "conversations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("agent_id", UUID(as_uuid=True), sa.ForeignKey("agents.id"), nullable=True),
        sa.Column("title", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── messages ──
    op.create_table(
        "messages",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("conversation_id", UUID(as_uuid=True), sa.ForeignKey("conversations.id"), nullable=False, index=True),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("canonical_text", JSONB, nullable=True),
        sa.Column("generated_sql", sa.Text, nullable=True),
        sa.Column("query_result", JSONB, nullable=True),
        sa.Column("chart_config", JSONB, nullable=True),
        sa.Column("feedback", sa.String(10), nullable=True),
        sa.Column("feedback_comment", sa.Text, nullable=True),
        sa.Column("execution_trace", JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── prompt_templates ──
    op.create_table(
        "prompt_templates",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("template", sa.Text, nullable=False),
        sa.Column("variables", JSONB, nullable=True),
        sa.Column("current_version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── prompt_versions ──
    op.create_table(
        "prompt_versions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("prompt_template_id", UUID(as_uuid=True), sa.ForeignKey("prompt_templates.id"), nullable=False, index=True),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("template", sa.Text, nullable=False),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("prompt_template_id", "version"),
    )

    # ── sql_examples ──
    op.create_table(
        "sql_examples",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("question", sa.Text, nullable=False),
        sa.Column("sql", sa.Text, nullable=False),
        sa.Column("explanation", sa.Text, nullable=True),
        sa.Column("canonical_text", JSONB, nullable=True),
        sa.Column("question_embedding", sa.Text, nullable=True),
        sa.Column("datasource_id", UUID(as_uuid=True), sa.ForeignKey("datasources.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.execute("ALTER TABLE sql_examples ALTER COLUMN question_embedding TYPE vector(1024) USING NULL")

    # ── knowledge_documents ──
    op.create_table(
        "knowledge_documents",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("title", sa.String(200), nullable=True),
        sa.Column("source_url", sa.Text, nullable=True),
        sa.Column("file_path", sa.Text, nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── knowledge_chunks ──
    op.create_table(
        "knowledge_chunks",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("knowledge_documents.id"), nullable=False, index=True),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("content_embedding", sa.Text, nullable=True),
        sa.Column("chunk_index", sa.Integer, nullable=True),
        sa.Column("metadata", JSONB, nullable=True),
    )
    op.execute("ALTER TABLE knowledge_chunks ALTER COLUMN content_embedding TYPE vector(1024) USING NULL")

    # ── evaluation_sets ──
    op.create_table(
        "evaluation_sets",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── evaluation_cases ──
    op.create_table(
        "evaluation_cases",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("eval_set_id", UUID(as_uuid=True), sa.ForeignKey("evaluation_sets.id"), nullable=False, index=True),
        sa.Column("question", sa.Text, nullable=False),
        sa.Column("gold_canonical_text", JSONB, nullable=True),
        sa.Column("gold_sql", sa.Text, nullable=False),
        sa.Column("gold_result", JSONB, nullable=True),
        sa.Column("tags", JSONB, nullable=False, server_default="[]"),
    )

    # ── evaluation_runs ──
    op.create_table(
        "evaluation_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("eval_set_id", UUID(as_uuid=True), sa.ForeignKey("evaluation_sets.id"), nullable=False, index=True),
        sa.Column("agent_id", UUID(as_uuid=True), sa.ForeignKey("agents.id"), nullable=False),
        sa.Column("agent_version", sa.Integer, nullable=True),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("metrics", JSONB, nullable=True),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("finished_at", sa.DateTime, nullable=True),
    )

    # ── audit_logs ──
    op.create_table(
        "audit_logs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(50), nullable=True),
        sa.Column("resource_id", UUID(as_uuid=True), nullable=True),
        sa.Column("detail", JSONB, nullable=True),
        sa.Column("ip_address", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    # ── publish_requests ──
    op.create_table(
        "publish_requests",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False, index=True),
        sa.Column("agent_id", UUID(as_uuid=True), sa.ForeignKey("agents.id"), nullable=False),
        sa.Column("agent_version", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("submitted_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("reviewed_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("review_comment", sa.Text, nullable=True),
        sa.Column("canary_percentage", sa.Integer, nullable=False, server_default="0"),
        sa.Column("submitted_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("reviewed_at", sa.DateTime, nullable=True),
    )


def downgrade() -> None:
    tables = [
        "publish_requests", "audit_logs", "evaluation_runs", "evaluation_cases",
        "evaluation_sets", "knowledge_chunks", "knowledge_documents", "sql_examples",
        "prompt_versions", "prompt_templates", "messages", "conversations",
        "semantic_calculated_fields", "semantic_relationships", "semantic_metrics",
        "semantic_model_versions", "semantic_models", "agent_versions", "agents",
        "synonyms", "table_relations", "column_metadata", "table_metadata",
        "datasources", "quota_usage", "quotas", "role_policies", "data_policies",
        "user_roles", "roles", "users", "tenants",
    ]
    for t in tables:
        op.drop_table(t)
    op.execute("DROP EXTENSION IF EXISTS vector")
