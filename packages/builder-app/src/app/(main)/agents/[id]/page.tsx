"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { Button, Space, Drawer, Form, Input, Select, message, Modal, Divider, Tag, Timeline, Popconfirm, Tooltip, Card } from "antd";
import {
  SaveOutlined,
  BugOutlined,
  DeleteOutlined,
  ArrowLeftOutlined,
  ExclamationCircleOutlined,
  RobotOutlined,
  SearchOutlined,
  BranchesOutlined,
  ConsoleSqlOutlined,
  CodeOutlined,
  ApartmentOutlined,
  ThunderboltOutlined,
  SettingOutlined,
  PartitionOutlined,
  ColumnHeightOutlined,
  SendOutlined,
  HistoryOutlined,
  RollbackOutlined,
  CheckCircleOutlined,
  NodeIndexOutlined,
  PlusOutlined,
  MinusCircleOutlined,
} from "@ant-design/icons";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  Panel,
  useNodesState,
  useEdgesState,
  useReactFlow,
  ReactFlowProvider,
  addEdge,
  Handle,
  Position,
  type Connection,
  type Node,
  type Edge,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import "./agent-editor.css";
import { useParams, useRouter } from "next/navigation";
import { useAgent, useAgents, useAgentVersions, usePublishAgent, useRollbackAgentVersion, apiClient } from "@vela/api-client";

/* ── Node type definitions with visual config ── */

const NODE_DEFS = [
  { type: "llm_call",        label: "LLM 调用",     desc: "大模型推理",       color: "#6366f1", icon: <RobotOutlined /> },
  { type: "retrieval",       label: "向量检索",     desc: "知识/元数据检索",  color: "#22c55e", icon: <SearchOutlined /> },
  { type: "agent_call",      label: "Agent 调用",   desc: "调用其他 Agent",   color: "#f97316", icon: <NodeIndexOutlined /> },
  { type: "semantic_query",  label: "语义层查询",   desc: "结构化数据查询",   color: "#8b5cf6", icon: <ApartmentOutlined /> },
  { type: "sql_exec",        label: "SQL 执行",     desc: "数据库查询",       color: "#f59e0b", icon: <ConsoleSqlOutlined /> },
  { type: "condition",       label: "条件分支",     desc: "逻辑路由",         color: "#ec4899", icon: <BranchesOutlined /> },
  { type: "script",          label: "脚本",         desc: "自定义代码",       color: "#06b6d4", icon: <CodeOutlined /> },
] as const;

const NODE_DEF_MAP = new Map(NODE_DEFS.map((d) => [d.type, d]));

const RETRIEVAL_SOURCE_OPTIONS = [
  { value: "tables", label: "表元数据" },
  { value: "columns", label: "列元数据" },
  { value: "examples", label: "SQL 示例" },
  { value: "knowledge", label: "知识库文档" },
];

/* ── Custom Node Component ── */

function VelaNode({ data }: NodeProps) {
  const def = NODE_DEF_MAP.get(data.nodeType as string);
  const color = def?.color ?? "#94a3b8";
  const icon = def?.icon ?? <ThunderboltOutlined />;
  const typeLabel = def?.label ?? (data.nodeType as string);
  const inputs = (data.inputs ?? {}) as Record<string, string>;
  const outputs = (data.outputs ?? []) as string[];
  const inputCount = Object.keys(inputs).length;
  const outputCount = outputs.length;

  return (
    <>
      <Handle type="target" position={Position.Top} />
      <div className="vela-node-card">
        <div className="vela-node-header">
          <div className="vela-node-icon" style={{ background: color }}>
            {icon}
          </div>
          <div className="vela-node-info">
            <div className="node-name">{data.label as string}</div>
            <div className="node-type">{typeLabel}</div>
          </div>
        </div>
        {(inputCount > 0 || outputCount > 0) && (
          <div className="vela-node-body">
            {inputCount > 0 && (
              <span className="meta-item">
                <ThunderboltOutlined style={{ fontSize: 10 }} />
                {inputCount} 输入
              </span>
            )}
            {outputCount > 0 && (
              <span className="meta-item">
                <ThunderboltOutlined style={{ fontSize: 10 }} />
                {outputCount} 输出
              </span>
            )}
          </div>
        )}
      </div>
      <Handle type="source" position={Position.Bottom} />
    </>
  );
}

const customNodeTypes = { velaNode: VelaNode };

/* ── Metadata for each node on canvas ── */

interface NodeMeta {
  nodeType: string;
  config: Record<string, unknown>;
  inputs: Record<string, string>;
  outputs: string[];
}

let nodeIdCounter = 0;

/* ── Editor Inner Component ── */

function AgentEditorInner() {
  const params = useParams();
  const router = useRouter();
  const agentId = params.id as string;
  const { data: agent, refetch: refetchAgent } = useAgent(agentId);
  const { data: allAgents } = useAgents();
  const { data: versionsData, refetch: refetchVersions } = useAgentVersions(agentId);
  const publishAgent = usePublishAgent();
  const rollbackVersion = useRollbackAgentVersion();
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [configDrawer, setConfigDrawer] = useState(false);
  const [versionDrawer, setVersionDrawer] = useState(false);
  const [edgeDrawer, setEdgeDrawer] = useState(false);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<Edge | null>(null);
  const [edgeForm] = Form.useForm();
  const [configForm] = Form.useForm();
  const nodeMetaRef = useRef<Map<string, NodeMeta>>(new Map());
  const dirtyRef = useRef(false);
  const reactFlowInstance = useReactFlow();

  // Other agents available for agent_call nodes (exclude self)
  const otherAgents = (allAgents?.items ?? []).filter((a: any) => a.id !== agentId);

  const buildNodeData = useCallback((nodeId: string, meta: NodeMeta) => ({
    label: nodeId,
    nodeType: meta.nodeType,
    inputs: meta.inputs,
    outputs: meta.outputs,
  }), []);

  useEffect(() => {
    if (!agent?.workflow_json) return;
    const wf = agent.workflow_json as any;
    nodeMetaRef.current.clear();

    const wfNodes: Node[] = (wf.nodes || []).map((n: any, i: number) => {
      const meta: NodeMeta = {
        nodeType: n.type,
        config: n.config || {},
        inputs: n.inputs || {},
        outputs: n.outputs || [],
      };
      nodeMetaRef.current.set(n.id, meta);
      return {
        id: n.id,
        type: "velaNode",
        position: n._position || { x: (i % 3) * 300, y: Math.floor(i / 3) * 180 },
        data: buildNodeData(n.id, meta),
      };
    });

    const wfEdges: Edge[] = (wf.edges || []).map((e: any, i: number) => {
      const hasCondition = !!e.condition;
      return {
        id: `e-${i}`,
        source: e.from,
        target: e.to,
        label: e.condition || undefined,
        animated: true,
        style: hasCondition
          ? { stroke: "#ec4899", strokeWidth: 2 }
          : { stroke: "#94a3b8", strokeWidth: 1.5 },
        labelStyle: hasCondition
          ? { fill: "#ec4899", fontWeight: 600, fontSize: 11 }
          : undefined,
        labelBgStyle: hasCondition
          ? { fill: "#fdf2f8", stroke: "#ec4899", strokeWidth: 0.5 }
          : undefined,
        labelBgPadding: hasCondition ? [6, 4] as [number, number] : undefined,
        labelBgBorderRadius: hasCondition ? 4 : undefined,
      };
    });

    nodeIdCounter = wfNodes.length;
    setNodes(wfNodes);
    setEdges(wfEdges);
    dirtyRef.current = false;
  }, [agent, buildNodeData]);

  /* ── Edge / Node change handlers with dirty tracking ── */

  const onConnect = useCallback(
    (connection: Connection) => {
      dirtyRef.current = true;
      const newEdgeId = `e-${Date.now()}`;
      const newEdge: Edge = {
        id: newEdgeId,
        source: connection.source!,
        target: connection.target!,
        sourceHandle: connection.sourceHandle ?? undefined,
        targetHandle: connection.targetHandle ?? undefined,
        animated: true,
        style: { stroke: "#94a3b8", strokeWidth: 1.5 },
      };
      setEdges((eds) => addEdge(newEdge, eds));

      const sourceMeta = nodeMetaRef.current.get(connection.source!);
      if (sourceMeta?.nodeType === "condition") {
        setTimeout(() => {
          setSelectedEdge(newEdge);
          edgeForm.resetFields();
          edgeForm.setFieldsValue({ condition: "" });
          setEdgeDrawer(true);
        }, 100);
      }
    },
    [setEdges, edgeForm],
  );

  const handleNodesChange: typeof onNodesChange = useCallback(
    (changes) => {
      if (changes.some((c) => c.type === "position" || c.type === "remove")) {
        dirtyRef.current = true;
      }
      onNodesChange(changes);
    },
    [onNodesChange],
  );

  const handleEdgesChange: typeof onEdgesChange = useCallback(
    (changes) => {
      if (changes.some((c) => c.type === "remove")) {
        dirtyRef.current = true;
      }
      onEdgesChange(changes);
    },
    [onEdgesChange],
  );

  /* ── Edge interactions ── */

  const onEdgeClick = useCallback((_: any, edge: Edge) => {
    setSelectedEdge(edge);
    edgeForm.resetFields();
    edgeForm.setFieldsValue({ condition: (edge.label as string) || "" });
    setEdgeDrawer(true);
  }, [edgeForm]);

  const getSourceBranches = useCallback((edgeOrId: Edge | string): string[] => {
    const sourceId = typeof edgeOrId === "string" ? edgeOrId : edgeOrId.source;
    const meta = nodeMetaRef.current.get(sourceId);
    if (meta?.nodeType !== "condition") return [];
    const branches = (meta.config.branches as Array<{ name: string; condition: string }>) || [];
    return branches.map((b) => b.name).filter(Boolean);
  }, []);

  const applyEdgeConfig = useCallback(() => {
    if (!selectedEdge) return;
    const values = edgeForm.getFieldsValue();
    const conditionLabel = (values.condition || "").trim();
    setEdges((eds) =>
      eds.map((e) =>
        e.id === selectedEdge.id
          ? {
              ...e,
              label: conditionLabel || undefined,
              style: conditionLabel
                ? { stroke: "#ec4899", strokeWidth: 2 }
                : { stroke: "#94a3b8", strokeWidth: 1.5 },
              labelStyle: conditionLabel
                ? { fill: "#ec4899", fontWeight: 600, fontSize: 11 }
                : undefined,
              labelBgStyle: conditionLabel
                ? { fill: "#fdf2f8", stroke: "#ec4899", strokeWidth: 0.5 }
                : undefined,
              labelBgPadding: conditionLabel ? [6, 4] as [number, number] : undefined,
              labelBgBorderRadius: conditionLabel ? 4 : undefined,
            }
          : e,
      ),
    );
    dirtyRef.current = true;
    message.success("边条件已保存");
    setEdgeDrawer(false);
  }, [selectedEdge, edgeForm, setEdges]);

  const removeEdgeCondition = useCallback(() => {
    if (!selectedEdge) return;
    edgeForm.setFieldsValue({ condition: "" });
    setEdges((eds) =>
      eds.map((e) =>
        e.id === selectedEdge.id
          ? { ...e, label: undefined, style: { stroke: "#94a3b8", strokeWidth: 1.5 }, labelStyle: undefined, labelBgStyle: undefined, labelBgPadding: undefined, labelBgBorderRadius: undefined }
          : e,
      ),
    );
    dirtyRef.current = true;
    message.success("条件已清除");
    setEdgeDrawer(false);
  }, [selectedEdge, edgeForm, setEdges]);

  /* ── Node interactions ── */

  const selectedNodeType = selectedNode ? nodeMetaRef.current.get(selectedNode.id)?.nodeType : null;

  const onNodeClick = useCallback((_: any, node: Node) => {
    setSelectedNode(node);
    const meta = nodeMetaRef.current.get(node.id);
    if (meta) {
      configForm.resetFields();
      const t = meta.nodeType;
      if (t === "llm_call") {
        configForm.setFieldsValue({
          model: meta.config.model || "deepseek-chat",
          temperature: meta.config.temperature ?? 0,
          max_tokens: meta.config.max_tokens ?? 2000,
          prompt_template: (meta.config.prompt_template as string) || "",
        });
      } else if (t === "agent_call") {
        configForm.setFieldsValue({ agent_id: meta.config.agent_id || undefined });
      } else if (t === "retrieval") {
        configForm.setFieldsValue({
          sources: meta.config.sources || ["tables", "columns", "examples"],
          vector_top_k: meta.config.vector_top_k ?? 20,
          reranker_top_k: meta.config.reranker_top_k ?? 5,
        });
      } else if (t === "sql_exec") {
        configForm.setFieldsValue({
          timeout: meta.config.timeout ?? 30,
          max_rows: meta.config.max_rows ?? 10000,
        });
      } else if (t === "condition") {
        const branches = (meta.config.branches as any[]) || [
          { name: "分支1", condition: "true" },
        ];
        configForm.setFieldsValue({ branches });
      } else if (t === "script") {
        configForm.setFieldsValue({
          code: (meta.config.code as string) || "",
        });
      }
    }
    setConfigDrawer(true);
  }, [configForm]);

  const addNode = useCallback((paletteType: string) => {
    nodeIdCounter += 1;
    const nodeId = `${paletteType}_${nodeIdCounter}`;

    const viewport = reactFlowInstance.getViewport();
    const x = (-viewport.x + 300) / viewport.zoom + Math.random() * 60;
    const y = (-viewport.y + 200) / viewport.zoom + Math.random() * 60;

    const defaultConfig: Record<string, unknown> = {};
    if (paletteType === "retrieval") {
      defaultConfig.sources = ["tables", "columns", "examples"];
      defaultConfig.vector_top_k = 20;
      defaultConfig.reranker_top_k = 5;
    } else if (paletteType === "sql_exec") {
      defaultConfig.timeout = 30;
      defaultConfig.max_rows = 10000;
    } else if (paletteType === "condition") {
      defaultConfig.branches = [
        { name: "满足条件", condition: "row_count > 0" },
        { name: "默认", condition: "true" },
      ];
    } else if (paletteType === "llm_call") {
      defaultConfig.model = "deepseek-chat";
      defaultConfig.temperature = 0;
      defaultConfig.max_tokens = 2000;
    }

    const meta: NodeMeta = { nodeType: paletteType, config: defaultConfig, inputs: {}, outputs: [] };
    nodeMetaRef.current.set(nodeId, meta);

    const newNode: Node = {
      id: nodeId,
      type: "velaNode",
      position: { x, y },
      data: buildNodeData(nodeId, meta),
    };

    setNodes((nds) => [...nds, newNode]);
    dirtyRef.current = true;
    message.success(`已添加「${NODE_DEF_MAP.get(paletteType)?.label || paletteType}」节点`);
  }, [setNodes, reactFlowInstance, buildNodeData]);

  const deleteSelectedNodes = useCallback(() => {
    const selectedIds = new Set(nodes.filter((n) => n.selected).map((n) => n.id));
    if (selectedIds.size === 0) {
      message.warning("请先选中要删除的节点");
      return;
    }
    selectedIds.forEach((id) => nodeMetaRef.current.delete(id));
    setNodes((nds) => nds.filter((n) => !selectedIds.has(n.id)));
    setEdges((eds) => eds.filter((e) => !selectedIds.has(e.source) && !selectedIds.has(e.target)));
    dirtyRef.current = true;
    message.success(`已删除 ${selectedIds.size} 个节点`);
  }, [nodes, setNodes, setEdges]);

  const applyNodeConfig = useCallback(() => {
    if (!selectedNode) return;
    const values = configForm.getFieldsValue();
    const meta = nodeMetaRef.current.get(selectedNode.id);
    if (!meta) return;

    const t = meta.nodeType;
    if (t === "agent_call") {
      meta.config = { ...meta.config, agent_id: values.agent_id };
    } else if (t === "retrieval") {
      meta.config = {
        ...meta.config,
        sources: values.sources,
        vector_top_k: Number(values.vector_top_k) || 20,
        reranker_top_k: Number(values.reranker_top_k) || 5,
      };
    } else if (t === "sql_exec") {
      meta.config = {
        ...meta.config,
        timeout: Number(values.timeout) || 30,
        max_rows: Number(values.max_rows) || 10000,
      };
    } else if (t === "condition") {
      meta.config = { ...meta.config, branches: values.branches || [] };
    } else if (t === "script") {
      meta.config = { ...meta.config, code: values.code || "" };
    } else {
      meta.config = {
        ...meta.config,
        model: values.model,
        temperature: Number(values.temperature),
        max_tokens: Number(values.max_tokens),
        prompt_template: values.prompt_template || undefined,
      };
    }

    dirtyRef.current = true;
    message.success("配置已保存");
    setConfigDrawer(false);
  }, [selectedNode, configForm]);

  /* ── Auto-layout (topological layered layout) ── */

  const autoLayout = useCallback((direction: "vertical" | "horizontal" = "vertical") => {
    if (nodes.length === 0) return;

    const NODE_W = 220;
    const NODE_H = 80;
    const GAP_X = direction === "vertical" ? 60 : 100;
    const GAP_Y = direction === "vertical" ? 100 : 60;

    const adj = new Map<string, string[]>();
    const inDeg = new Map<string, number>();
    nodes.forEach((n) => {
      adj.set(n.id, []);
      inDeg.set(n.id, 0);
    });
    edges.forEach((e) => {
      adj.get(e.source)?.push(e.target);
      inDeg.set(e.target, (inDeg.get(e.target) || 0) + 1);
    });

    const layers: string[][] = [];
    let queue = nodes.filter((n) => (inDeg.get(n.id) || 0) === 0).map((n) => n.id);
    const visited = new Set<string>();

    while (queue.length > 0) {
      layers.push([...queue]);
      queue.forEach((id) => visited.add(id));
      const next: string[] = [];
      for (const id of queue) {
        for (const child of adj.get(id) || []) {
          inDeg.set(child, (inDeg.get(child) || 0) - 1);
          if ((inDeg.get(child) || 0) <= 0 && !visited.has(child)) {
            next.push(child);
            visited.add(child);
          }
        }
      }
      queue = next;
    }

    const remaining = nodes.filter((n) => !visited.has(n.id)).map((n) => n.id);
    if (remaining.length > 0) layers.push(remaining);

    const posMap = new Map<string, { x: number; y: number }>();

    if (direction === "vertical") {
      layers.forEach((layer, layerIdx) => {
        const totalWidth = layer.length * NODE_W + (layer.length - 1) * GAP_X;
        const startX = -totalWidth / 2;
        layer.forEach((id, idx) => {
          posMap.set(id, {
            x: startX + idx * (NODE_W + GAP_X),
            y: layerIdx * (NODE_H + GAP_Y),
          });
        });
      });
    } else {
      layers.forEach((layer, layerIdx) => {
        const totalHeight = layer.length * NODE_H + (layer.length - 1) * GAP_Y;
        const startY = -totalHeight / 2;
        layer.forEach((id, idx) => {
          posMap.set(id, {
            x: layerIdx * (NODE_W + GAP_X),
            y: startY + idx * (NODE_H + GAP_Y),
          });
        });
      });
    }

    setNodes((nds) =>
      nds.map((n) => ({
        ...n,
        position: posMap.get(n.id) || n.position,
      })),
    );

    dirtyRef.current = true;

    setTimeout(() => {
      reactFlowInstance.fitView({ padding: 0.2, duration: 300 });
    }, 50);

    message.success("自动排版完成");
  }, [nodes, edges, setNodes, reactFlowInstance]);

  /* ── Serialization ── */

  const buildWorkflowJson = useCallback(() => {
    const wf = agent?.workflow_json as any;
    if (!wf) return wf;
    return {
      ...wf,
      nodes: nodes.map((n) => {
        const meta = nodeMetaRef.current.get(n.id);
        return {
          id: n.id,
          type: meta?.nodeType || "llm_call",
          config: meta?.config || {},
          inputs: meta?.inputs || {},
          outputs: meta?.outputs || [],
          _position: n.position,
        };
      }),
      edges: edges.map((e) => ({
        from: e.source,
        to: e.target,
        condition: (e.label as string) || undefined,
      })),
    };
  }, [agent, nodes, edges]);

  const handleSave = useCallback(async () => {
    try {
      const updatedJson = buildWorkflowJson();
      await apiClient.put(`/api/builder/agents/${params.id}`, {
        workflow_json: updatedJson,
        changelog: "Updated via canvas editor",
      });
      dirtyRef.current = false;
      message.success("保存成功");
    } catch (e: any) {
      message.error(e.message);
    }
  }, [buildWorkflowJson, params.id]);

  const handleBack = useCallback(() => {
    if (!dirtyRef.current) {
      router.push("/agents");
      return;
    }
    Modal.confirm({
      title: "有未保存的更改",
      icon: <ExclamationCircleOutlined />,
      content: "当前编排内容已修改但尚未保存，是否保存后再离开？",
      okText: "保存并离开",
      cancelText: "不保存，直接离开",
      closable: true,
      onOk: async () => {
        await handleSave();
        router.push("/agents");
      },
      onCancel: () => {
        dirtyRef.current = false;
        router.push("/agents");
      },
    });
  }, [handleSave, router]);

  const handlePublish = useCallback(async () => {
    if (dirtyRef.current) {
      message.warning("请先保存更改后再发布");
      return;
    }
    try {
      const res = await publishAgent.mutateAsync(agentId);
      message.success(`发布成功，当前版本 v${res.published_version}`);
      refetchAgent();
      refetchVersions();
    } catch (e: any) {
      message.error(e?.message || "发布失败");
    }
  }, [agentId, publishAgent, refetchAgent, refetchVersions]);

  const handleRollback = useCallback(async (version: number) => {
    try {
      const res = await rollbackVersion.mutateAsync({ agentId, version });
      message.success(`已回滚到 v${version}，生成新版本 v${res.new_version}`);
      refetchAgent();
      refetchVersions();
    } catch (e: any) {
      message.error(e?.message || "回滚失败");
    }
  }, [agentId, rollbackVersion, refetchAgent, refetchVersions]);

  /* ── Selected node def for drawer ── */
  const selectedDef = selectedNode ? NODE_DEF_MAP.get(nodeMetaRef.current.get(selectedNode.id)?.nodeType || "") : null;

  /* ── Render config form fields based on node type ── */
  const renderConfigFields = () => {
    if (selectedNodeType === "agent_call") {
      return (
        <>
          <Form.Item name="agent_id" label="目标 Agent" rules={[{ required: true, message: "请选择要调用的 Agent" }]}>
            <Select
              placeholder="选择要调用的 Agent"
              showSearch
              optionFilterProp="label"
              options={otherAgents.map((a: any) => ({
                value: a.id,
                label: `${a.name}${a.status === "published" ? " (已发布)" : ""}`,
              }))}
            />
          </Form.Item>
          <div style={{ padding: "8px 12px", background: "#fff7ed", borderRadius: 6, fontSize: 12, color: "#c2410c", lineHeight: 1.5, marginBottom: 16 }}>
            Agent 调用节点会将当前查询传递给目标 Agent 执行，并返回其查询结果。可用于实现多 Agent 协作和路由。
          </div>
        </>
      );
    }

    if (selectedNodeType === "retrieval") {
      return (
        <>
          <Form.Item name="sources" label="检索源" rules={[{ required: true, message: "至少选择一个检索源" }]}>
            <Select mode="multiple" placeholder="选择检索源" options={RETRIEVAL_SOURCE_OPTIONS} />
          </Form.Item>
          <Space style={{ width: "100%" }} size={12}>
            <Form.Item name="vector_top_k" label="向量检索 Top-K" style={{ flex: 1 }}>
              <Input type="number" min={1} max={100} />
            </Form.Item>
            <Form.Item name="reranker_top_k" label="重排序 Top-K" style={{ flex: 1 }}>
              <Input type="number" min={1} max={50} />
            </Form.Item>
          </Space>
          <div style={{ padding: "8px 12px", background: "#f0fdf4", borderRadius: 6, fontSize: 12, color: "#166534", lineHeight: 1.5, marginBottom: 16 }}>
            选择"知识库文档"源可检索已上传的知识库内容，实现 RAG 增强。
          </div>
        </>
      );
    }

    if (selectedNodeType === "sql_exec") {
      return (
        <>
          <Space style={{ width: "100%" }} size={12}>
            <Form.Item name="timeout" label="超时时间 (秒)" style={{ flex: 1 }}>
              <Input type="number" min={1} max={300} />
            </Form.Item>
            <Form.Item name="max_rows" label="最大返回行数" style={{ flex: 1 }}>
              <Input type="number" min={1} max={100000} />
            </Form.Item>
          </Space>
          <div style={{ padding: "8px 12px", background: "#fffbeb", borderRadius: 6, fontSize: 12, color: "#92400e", lineHeight: 1.5, marginBottom: 16 }}>
            SQL 执行节点接收上游节点传入的 SQL 语句，在目标数据源上执行并返回查询结果。不涉及 LLM。
          </div>
        </>
      );
    }

    if (selectedNodeType === "condition") {
      return (
        <>
          <div style={{ marginBottom: 12, fontSize: 13, color: "#344054", fontWeight: 500 }}>
            分支规则 <span style={{ fontWeight: 400, color: "#98a2b3" }}>（从上到下匹配，命中即停）</span>
          </div>
          <Form.List name="branches">
            {(fields, { add, remove }) => (
              <>
                {fields.map(({ key, name, ...restField }) => (
                  <Card key={key} size="small" style={{ marginBottom: 8, borderRadius: 8, background: "#fafafa" }}>
                    <div style={{ display: "flex", gap: 8, alignItems: "flex-start" }}>
                      <div style={{ flex: 1 }}>
                        <Form.Item
                          {...restField}
                          name={[name, "name"]}
                          rules={[{ required: true, message: "分支名称" }]}
                          style={{ marginBottom: 6 }}
                        >
                          <Input placeholder="分支名称，如：有数据、无结果" size="small" />
                        </Form.Item>
                        <Form.Item
                          {...restField}
                          name={[name, "condition"]}
                          rules={[{ required: true, message: "条件表达式" }]}
                          style={{ marginBottom: 0 }}
                        >
                          <Input
                            placeholder='条件表达式，如：row_count > 0'
                            size="small"
                            style={{ fontFamily: "monospace", fontSize: 12 }}
                          />
                        </Form.Item>
                      </div>
                      {fields.length > 1 && (
                        <MinusCircleOutlined
                          style={{ color: "#ff4d4f", marginTop: 8, cursor: "pointer" }}
                          onClick={() => remove(name)}
                        />
                      )}
                    </div>
                  </Card>
                ))}
                <Button
                  type="dashed"
                  onClick={() => add({ name: "", condition: "" })}
                  block
                  icon={<PlusOutlined />}
                  style={{ marginBottom: 12 }}
                >
                  添加分支
                </Button>
              </>
            )}
          </Form.List>
          <div style={{ padding: "8px 12px", background: "#fdf2f8", borderRadius: 6, fontSize: 12, color: "#9d174d", lineHeight: 1.5, marginBottom: 16 }}>
            条件分支是纯逻辑判断，不使用 LLM。从上到下依次判断条件，命中第一个为 true 的分支。最后一个分支可设为 <code style={{ background: "#fce7f3", padding: "1px 4px", borderRadius: 3 }}>true</code> 作为兜底默认分支。连接边时将 branch name 设为边的 condition 标签即可路由。
          </div>
        </>
      );
    }

    if (selectedNodeType === "script") {
      return (
        <>
          <Form.Item name="code" label="Python 代码">
            <Input.TextArea
              rows={12}
              placeholder={'# 可用变量: inputs (上游输出)\n# 将结果写入 result 字典\nresult = {"value": len(inputs.get("rows", []))}'}
              style={{ fontFamily: "monospace", fontSize: 12 }}
            />
          </Form.Item>
          <div style={{ padding: "8px 12px", background: "#ecfeff", borderRadius: 6, fontSize: 12, color: "#155e75", lineHeight: 1.5, marginBottom: 16 }}>
            脚本节点在受限沙箱中执行 Python 代码。通过 inputs 访问上游数据，将结果写入 result 字典。
          </div>
        </>
      );
    }

    if (selectedNodeType === "semantic_query") {
      return (
        <div style={{ padding: "8px 12px", background: "#f5f3ff", borderRadius: 6, fontSize: 12, color: "#5b21b6", lineHeight: 1.5, marginBottom: 16 }}>
          语义层查询节点从语义模型中解析指标表达式和 JOIN 关系，无需额外配置。输入需要 canonical_text（结构化查询意图），输出包含 resolved_schema、metric_expressions 和 join_clauses。
        </div>
      );
    }

    // Default: LLM call
    return (
      <>
        <Form.Item name="model" label="模型">
          <Select
            options={[
              { value: "deepseek-chat", label: "DeepSeek Chat" },
              { value: "gpt-4o", label: "GPT-4o" },
              { value: "claude-sonnet", label: "Claude Sonnet" },
            ]}
          />
        </Form.Item>
        <Space style={{ width: "100%" }} size={12}>
          <Form.Item name="temperature" label="Temperature" style={{ flex: 1 }}>
            <Input type="number" min={0} max={2} step={0.1} />
          </Form.Item>
          <Form.Item name="max_tokens" label="Max Tokens" style={{ flex: 1 }}>
            <Input type="number" min={1} step={100} />
          </Form.Item>
        </Space>
        <Form.Item name="prompt_template" label="Prompt 模板">
          <Input.TextArea
            rows={8}
            placeholder="输入 Prompt 模板，可使用 {{variable}} 引用变量"
            style={{ fontFamily: "monospace", fontSize: 12 }}
          />
        </Form.Item>
      </>
    );
  };

  /* ── Render ── */

  return (
    <div className="agent-editor">
      {/* ── Toolbar ── */}
      <div className="agent-editor-toolbar">
        <div className="agent-editor-toolbar-left">
          <Button type="text" className="back-btn" icon={<ArrowLeftOutlined />} onClick={handleBack} />
          <span className="agent-name">{agent?.name || "Agent"}</span>
          {agent?.status === "published" ? (
            <Tag color="green" style={{ marginLeft: 8 }}>已发布 v{agent.published_version}</Tag>
          ) : (
            <Tag color="blue" style={{ marginLeft: 8 }}>草稿</Tag>
          )}
        </div>
        <div className="agent-editor-toolbar-right">
          <Button
            className="toolbar-btn"
            icon={<HistoryOutlined />}
            onClick={() => setVersionDrawer(true)}
          >
            版本历史
          </Button>
          <Button
            className="toolbar-btn"
            icon={<DeleteOutlined />}
            onClick={deleteSelectedNodes}
          >
            删除
          </Button>
          <Button
            className="toolbar-btn"
            icon={<BugOutlined />}
            onClick={async () => {
              try {
                const wf = buildWorkflowJson();
                const res = await apiClient.post<any>(`/api/builder/agents/${agentId}/debug`, {
                  workflow_json: wf,
                  inputs: {},
                });
                if (res.status === "error") {
                  Modal.error({ title: "调试失败", content: res.message });
                } else {
                  Modal.success({
                    title: "调试完成",
                    width: 520,
                    content: (
                      <div style={{ marginTop: 12 }}>
                        <p>节点数: {res.node_count}，边数: {res.edge_count}</p>
                        <p style={{ fontWeight: 600, marginBottom: 4 }}>执行计划:</p>
                        {(res.execution_plan || []).map((layer: any) => (
                          <div key={layer.layer} style={{ marginBottom: 4, fontSize: 13 }}>
                            Layer {layer.layer}: {layer.nodes.join(" → ")}
                          </div>
                        ))}
                        <p style={{ fontWeight: 600, marginTop: 8, marginBottom: 4 }}>节点结果:</p>
                        <pre style={{ fontSize: 11, background: "#f5f5f5", padding: 8, borderRadius: 6, maxHeight: 200, overflow: "auto" }}>
                          {JSON.stringify(res.results, null, 2)}
                        </pre>
                      </div>
                    ),
                  });
                }
              } catch (e: any) {
                message.error(e.message || "调试运行失败");
              }
            }}
          >
            调试运行
          </Button>
          <Button
            className="toolbar-btn toolbar-btn-save"
            icon={<SaveOutlined />}
            onClick={handleSave}
          >
            保存
          </Button>
          <Button
            type="primary"
            className="toolbar-btn"
            icon={<SendOutlined />}
            onClick={handlePublish}
            loading={publishAgent.isPending}
            style={{ background: "#52c41a", borderColor: "#52c41a" }}
          >
            发布
          </Button>
        </div>
      </div>

      {/* ── Canvas ── */}
      <div className="agent-editor-canvas">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={customNodeTypes}
          onNodesChange={handleNodesChange}
          onEdgesChange={handleEdgesChange}
          onConnect={onConnect}
          onNodeClick={onNodeClick}
          onEdgeClick={onEdgeClick}
          fitView
          deleteKeyCode={["Backspace", "Delete"]}
          defaultEdgeOptions={{ animated: true, style: { stroke: "#94a3b8", strokeWidth: 1.5 } }}
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={20} size={1} color="#e2e8f0" />
          <Controls showInteractive={false} />
          <MiniMap
            nodeColor={(n) => NODE_DEF_MAP.get(nodeMetaRef.current.get(n.id)?.nodeType || "")?.color || "#94a3b8"}
            maskColor="rgba(247,248,250,0.7)"
          />

          {/* ── Bottom Layout Bar ── */}
          <Panel position="bottom-center" style={{ margin: 0 }}>
            <div className="auto-layout-bar">
              <button className="layout-btn" onClick={() => autoLayout("vertical")}>
                <PartitionOutlined /> 垂直排版
              </button>
              <span className="layout-divider" />
              <button className="layout-btn" onClick={() => autoLayout("horizontal")}>
                <ColumnHeightOutlined style={{ transform: "rotate(90deg)" }} /> 水平排版
              </button>
            </div>
          </Panel>

          {/* ── Node Palette ── */}
          <Panel position="top-right" style={{ margin: 0 }}>
            <div className="node-palette">
              <div className="node-palette-card">
                <div className="node-palette-header">
                  <span>添加节点</span>
                  <span className="hint">点击添加</span>
                </div>
                <div className="node-palette-list">
                  {NODE_DEFS.map((def) => (
                    <button
                      key={def.type}
                      className="node-palette-item"
                      onClick={() => addNode(def.type)}
                    >
                      <span className="palette-icon" style={{ background: def.color }}>
                        {def.icon}
                      </span>
                      <span className="palette-text">
                        <span className="palette-label">{def.label}</span>
                        <span className="palette-desc">{def.desc}</span>
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </Panel>
        </ReactFlow>
      </div>

      {/* ── Config Drawer ── */}
      <Drawer
        title={null}
        open={configDrawer}
        onClose={() => setConfigDrawer(false)}
        width={420}
        className="config-drawer"
        styles={{ header: { display: "none" } }}
      >
        <div className="drawer-node-header">
          <div
            className="drawer-node-icon"
            style={{ background: selectedDef?.color ?? "#94a3b8" }}
          >
            {selectedDef?.icon ?? <SettingOutlined />}
          </div>
          <div>
            <div className="drawer-node-title">{selectedNode?.id}</div>
            <div className="drawer-node-type">{selectedDef?.label ?? "节点配置"}</div>
          </div>
        </div>

        <Form form={configForm} layout="vertical">
          {renderConfigFields()}
          <Divider style={{ margin: "12px 0" }} />
          <Button type="primary" block size="large" onClick={applyNodeConfig} style={{ borderRadius: 8 }}>
            应用配置
          </Button>
        </Form>
      </Drawer>

      {/* ── Edge Condition Drawer ── */}
      <Drawer
        title={null}
        open={edgeDrawer}
        onClose={() => setEdgeDrawer(false)}
        width={380}
        className="config-drawer"
        styles={{ header: { display: "none" } }}
      >
        <div className="drawer-node-header">
          <div className="drawer-node-icon" style={{ background: "#ec4899" }}>
            <BranchesOutlined />
          </div>
          <div>
            <div className="drawer-node-title">
              {selectedEdge?.source} → {selectedEdge?.target}
            </div>
            <div className="drawer-node-type">边条件配置</div>
          </div>
        </div>

        <Form form={edgeForm} layout="vertical">
          {(() => {
            const branches = selectedEdge ? getSourceBranches(selectedEdge) : [];
            const sourceType = selectedEdge
              ? nodeMetaRef.current.get(selectedEdge.source)?.nodeType
              : null;
            return (
              <>
                {sourceType === "condition" && branches.length > 0 ? (
                  <>
                    <div style={{ padding: "8px 12px", background: "#fdf2f8", borderRadius: 6, fontSize: 12, color: "#9d174d", lineHeight: 1.6, marginBottom: 16 }}>
                      源节点是<strong>条件分支</strong>，请选择此边对应的分支。边的条件会自动设为 <code style={{ background: "#fce7f3", padding: "1px 4px", borderRadius: 3 }}>branch == &quot;分支名&quot;</code>。
                    </div>
                    <Form.Item label="选择分支" name="condition">
                      <Select
                        placeholder="选择条件分支..."
                        allowClear
                        options={[
                          ...branches.map((b) => ({ value: `branch == "${b}"`, label: b })),
                          { value: `branch == "default"`, label: "默认 (default)" },
                        ]}
                      />
                    </Form.Item>
                  </>
                ) : (
                  <>
                    <div style={{ padding: "8px 12px", background: "#f0f9ff", borderRadius: 6, fontSize: 12, color: "#1e40af", lineHeight: 1.6, marginBottom: 16 }}>
                      输入条件表达式，使用上游节点输出变量。例如：<br />
                      <code style={{ background: "#e0f2fe", padding: "1px 4px", borderRadius: 3 }}>score &gt;= 0.8</code>、
                      <code style={{ background: "#e0f2fe", padding: "1px 4px", borderRadius: 3 }}>intent == &quot;data_query&quot;</code>
                      <br />留空表示无条件（始终执行）。
                    </div>
                    <Form.Item label="条件表达式" name="condition">
                      <Input.TextArea
                        placeholder='例: branch == "高优先级"'
                        autoSize={{ minRows: 2, maxRows: 4 }}
                        style={{ fontFamily: "monospace", fontSize: 12 }}
                      />
                    </Form.Item>
                  </>
                )}
              </>
            );
          })()}
          <Divider style={{ margin: "12px 0" }} />
          <Space style={{ width: "100%" }} direction="vertical">
            <Button type="primary" block size="large" onClick={applyEdgeConfig} style={{ borderRadius: 8 }}>
              应用条件
            </Button>
            {selectedEdge?.label && (
              <Button block size="large" danger onClick={removeEdgeCondition} style={{ borderRadius: 8 }}>
                清除条件
              </Button>
            )}
          </Space>
        </Form>
      </Drawer>

      {/* ── Version History Drawer ── */}
      <Drawer
        title="版本历史"
        open={versionDrawer}
        onClose={() => setVersionDrawer(false)}
        width={420}
      >
        {versionsData?.items && versionsData.items.length > 0 ? (
          <Timeline
            items={versionsData.items.map((v) => ({
              key: v.id,
              color: v.version === versionsData.published_version ? "green" : "gray",
              dot: v.version === versionsData.published_version
                ? <CheckCircleOutlined style={{ fontSize: 16 }} />
                : undefined,
              children: (
                <div style={{ paddingBottom: 4 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                    <span style={{ fontWeight: 600, fontSize: 14 }}>v{v.version}</span>
                    {v.version === versionsData.published_version && (
                      <Tag color="green" style={{ margin: 0 }}>当前发布版本</Tag>
                    )}
                  </div>
                  <div style={{ color: "#666", fontSize: 13, marginBottom: 4 }}>
                    {v.changelog || "无变更说明"}
                  </div>
                  <div style={{ color: "#999", fontSize: 12, marginBottom: 8 }}>
                    {new Date(v.created_at).toLocaleString("zh-CN")}
                  </div>
                  <Popconfirm
                    title={`确认回滚到 v${v.version}？`}
                    description="将基于该版本的工作流创建新版本并恢复编辑器内容"
                    onConfirm={() => handleRollback(v.version)}
                    okText="确认回滚"
                    cancelText="取消"
                  >
                    <Tooltip title="回滚到此版本">
                      <Button
                        size="small"
                        icon={<RollbackOutlined />}
                        loading={rollbackVersion.isPending}
                      >
                        回滚
                      </Button>
                    </Tooltip>
                  </Popconfirm>
                </div>
              ),
            }))}
          />
        ) : (
          <div style={{ textAlign: "center", color: "#999", padding: "40px 0" }}>
            暂无版本记录
          </div>
        )}
      </Drawer>
    </div>
  );
}

export default function AgentEditorPage() {
  return (
    <ReactFlowProvider>
      <AgentEditorInner />
    </ReactFlowProvider>
  );
}
