/* ====== Auth ====== */
export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface User {
  id: string;
  tenant_id: string;
  email: string;
  name: string;
  status: string;
  created_at: string;
}

/* ====== Tenant ====== */
export interface Tenant {
  id: string;
  name: string;
  slug: string;
  settings: Record<string, unknown>;
  created_at: string;
}

/* ====== Role ====== */
export interface Role {
  id: string;
  tenant_id: string;
  name: string;
  permissions: Record<string, boolean>;
}

/* ====== Datasource ====== */
export interface Datasource {
  id: string;
  tenant_id: string;
  name: string;
  db_type: string;
  connection_config: Record<string, unknown>;
  status: string;
  created_at: string;
}

export interface DatasourceCreate {
  name: string;
  db_type: string;
  connection_config: Record<string, unknown>;
}

/* ====== Table / Column Metadata ====== */
export interface TableMetadata {
  id: string;
  datasource_id: string;
  table_name: string;
  description: string;
  tags: string[];
}

export interface ColumnMetadata {
  id: string;
  table_metadata_id: string;
  column_name: string;
  data_type: string;
  description: string;
  enum_values: Record<string, string> | null;
  is_primary_key: boolean;
}

/* ====== Semantic Layer ====== */
export interface SemanticModel {
  id: string;
  tenant_id: string;
  datasource_id: string;
  name: string;
  description: string;
  model_json: Record<string, unknown>;
  current_version: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface SemanticMetric {
  id: string;
  semantic_model_id: string;
  name: string;
  display_name: string;
  expression: string;
  description: string;
  synonyms: string[];
  time_grain_column: string;
  filters: unknown[];
}

export interface SemanticRelationship {
  id: string;
  semantic_model_id: string;
  name: string;
  from_model: string;
  from_column: string;
  to_model: string;
  to_column: string;
  relationship_type: string;
  join_type: string;
}

/* ====== Agent ====== */
export interface Agent {
  id: string;
  tenant_id: string;
  name: string;
  description: string;
  agent_type: string;
  workflow_json: Record<string, unknown>;
  status: string;
  published_version: number | null;
  is_default?: boolean;
  created_at: string;
  updated_at: string;
}

export interface AgentCreate {
  name: string;
  description?: string;
  agent_type?: string;
  workflow_json: Record<string, unknown>;
}

export interface AgentVersion {
  id: string;
  agent_id: string;
  version: number;
  changelog: string | null;
  created_by: string | null;
  created_at: string;
}

export interface AgentVersionList {
  items: AgentVersion[];
  published_version: number | null;
}

/* ====== Prompt ====== */
export interface PromptTemplate {
  id: string;
  tenant_id: string;
  name: string;
  template: string;
  variables: Record<string, unknown> | null;
  current_version: number;
  created_at: string;
}

/* ====== Conversation / Message ====== */
export interface Conversation {
  id: string;
  tenant_id: string;
  user_id: string;
  agent_id: string;
  title: string;
  created_at: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  canonical_text: CanonicalText | null;
  generated_sql: string | null;
  query_result: QueryResult | null;
  chart_config: ChartConfig | null;
  feedback: string | null;
  feedback_comment: string | null;
  created_at: string;
}

export interface CanonicalText {
  intent: string;
  metrics: string[];
  dimensions: string[];
  filters: Array<{ field: string; op: string; value: unknown }>;
  sort?: { field: string; direction: "asc" | "desc" } | null;
  limit?: number | null;
}

export interface QueryResult {
  columns: string[];
  rows: Record<string, unknown>[];
  row_count: number;
}

export interface ChartConfig {
  chartType: "line" | "bar" | "pie";
  xField?: string;
  yField?: string;
  title?: string;
}

/* ====== Chat Request ====== */
export interface ChatRequest {
  message: string;
  conversation_id?: string;
  agent_id?: string;
}

/* ====== SQL Example ====== */
export interface SQLExample {
  id: string;
  tenant_id: string;
  question: string;
  sql: string;
  explanation: string;
  datasource_id: string;
  created_at: string;
}

/* ====== Evaluation ====== */
export interface EvaluationSet {
  id: string;
  tenant_id: string;
  name: string;
  created_at: string;
}

export interface EvaluationCase {
  id: string;
  eval_set_id: string;
  question: string;
  gold_sql: string;
  gold_result: unknown;
  tags: string[];
}

export interface EvaluationRun {
  id: string;
  eval_set_id: string;
  agent_id: string;
  agent_version: number;
  status: string;
  metrics: Record<string, unknown>;
  started_at: string;
  finished_at: string | null;
}

/* ====== Audit ====== */
export interface AuditLog {
  id: string;
  tenant_id: string;
  user_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  detail: Record<string, unknown>;
  created_at: string;
}

/* ====== Data Policy ====== */
export interface DataPolicy {
  id: string;
  tenant_id: string;
  name: string;
  rules: Record<string, unknown>;
  semantic_scope: Record<string, unknown> | null;
  created_at: string;
}

/* ====== Paginated ====== */
export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
