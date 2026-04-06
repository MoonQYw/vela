import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "./client";
import type {
  Paginated,
  Conversation,
  Message,
  Datasource,
  DatasourceCreate,
  TableMetadata,
  ColumnMetadata,
  SemanticModel,
  Agent,
  AgentCreate,
  PromptTemplate,
  SQLExample,
  EvaluationSet,
  EvaluationRun,
  User,
  Role,
  DataPolicy,
  AuditLog,
  TokenResponse,
  LoginRequest,
} from "./types";

// ─── Auth ───
export function useLogin() {
  return useMutation({
    mutationFn: (data: LoginRequest) =>
      apiClient.post<TokenResponse>("/api/auth/login", data),
  });
}

// ─── Conversations ───
export function useConversations() {
  return useQuery({
    queryKey: ["conversations"],
    queryFn: () => apiClient.get<Paginated<Conversation>>("/api/consumer/conversations"),
  });
}

export function useMessages(conversationId: string | undefined) {
  return useQuery({
    queryKey: ["messages", conversationId],
    queryFn: () => apiClient.get<Message[]>(`/api/consumer/conversations/${conversationId}/messages`),
    enabled: !!conversationId,
  });
}

// ─── Datasources ───
export function useDatasources() {
  return useQuery({
    queryKey: ["datasources"],
    queryFn: () => apiClient.get<Paginated<Datasource>>("/api/builder/datasources"),
  });
}

export function useCreateDatasource() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: DatasourceCreate) =>
      apiClient.post<Datasource>("/api/builder/datasources", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["datasources"] }),
  });
}

// ─── Table Metadata ───
export function useTableMetadata(datasourceId: string | undefined) {
  return useQuery({
    queryKey: ["tables", datasourceId],
    queryFn: () =>
      apiClient.get<Paginated<TableMetadata>>(
        `/api/builder/metadata/tables?datasource_id=${datasourceId}`
      ),
    enabled: !!datasourceId,
  });
}

export function useColumnMetadata(tableId: string | undefined) {
  return useQuery({
    queryKey: ["columns", tableId],
    queryFn: () =>
      apiClient.get<ColumnMetadata[]>(`/api/builder/metadata/tables/${tableId}/columns`),
    enabled: !!tableId,
  });
}

// ─── Semantic Layer ───
export function useSemanticModels() {
  return useQuery({
    queryKey: ["semantic-models"],
    queryFn: () => apiClient.get<Paginated<SemanticModel>>("/api/builder/semantic-layer"),
  });
}

export function useSemanticModel(id: string | undefined) {
  return useQuery({
    queryKey: ["semantic-model", id],
    queryFn: () => apiClient.get<SemanticModel>(`/api/builder/semantic-layer/${id}`),
    enabled: !!id,
  });
}

// ─── Agents ───
export function useAgents() {
  return useQuery({
    queryKey: ["agents"],
    queryFn: () => apiClient.get<Paginated<Agent>>("/api/builder/agents"),
  });
}

export function useAgent(id: string | undefined) {
  return useQuery({
    queryKey: ["agent", id],
    queryFn: () => apiClient.get<Agent>(`/api/builder/agents/${id}`),
    enabled: !!id,
  });
}

export function useCreateAgent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: AgentCreate) => apiClient.post<Agent>("/api/builder/agents", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["agents"] }),
  });
}

// ─── Prompts ───
export function usePromptTemplates() {
  return useQuery({
    queryKey: ["prompts"],
    queryFn: () => apiClient.get<Paginated<PromptTemplate>>("/api/builder/prompts"),
  });
}

// ─── SQL Examples ───
export function useSQLExamples() {
  return useQuery({
    queryKey: ["sql-examples"],
    queryFn: () => apiClient.get<Paginated<SQLExample>>("/api/builder/sql-examples"),
  });
}

// ─── Evaluation ───
export function useEvaluationSets() {
  return useQuery({
    queryKey: ["evaluation-sets"],
    queryFn: () => apiClient.get<Paginated<EvaluationSet>>("/api/builder/evaluation/sets"),
  });
}

export function useEvaluationRuns(setId: string | undefined) {
  return useQuery({
    queryKey: ["evaluation-runs", setId],
    queryFn: () =>
      apiClient.get<Paginated<EvaluationRun>>(`/api/builder/evaluation/sets/${setId}/runs`),
    enabled: !!setId,
  });
}

// ─── Admin: Users ───
export function useUsers() {
  return useQuery({
    queryKey: ["users"],
    queryFn: () => apiClient.get<Paginated<User>>("/api/admin/users"),
  });
}

// ─── Admin: Roles ───
export function useRoles() {
  return useQuery({
    queryKey: ["roles"],
    queryFn: () => apiClient.get<Paginated<Role>>("/api/admin/roles"),
  });
}

// ─── Admin: Policies ───
export function usePolicies() {
  return useQuery({
    queryKey: ["policies"],
    queryFn: () => apiClient.get<Paginated<DataPolicy>>("/api/admin/policies"),
  });
}

// ─── Admin: Audit Logs ───
export function useAuditLogs() {
  return useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiClient.get<Paginated<AuditLog>>("/api/admin/audit-logs"),
  });
}
