"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Typography, Button, Space, Drawer, Form, Input, Select, Card, Tag, message } from "antd";
import { SaveOutlined, BugOutlined, PlusOutlined } from "@ant-design/icons";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  Panel,
  useNodesState,
  useEdgesState,
  addEdge,
  type Connection,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useParams } from "next/navigation";
import { useAgent, apiClient } from "@chatbi/api-client";

const NODE_TYPES_PALETTE = [
  { type: "llm_call", label: "LLM 调用", color: "#1677ff" },
  { type: "retrieval", label: "向量检索", color: "#52c41a" },
  { type: "semantic_query", label: "语义层查询", color: "#722ed1" },
  { type: "sql_exec", label: "SQL 执行", color: "#fa8c16" },
  { type: "condition", label: "条件分支", color: "#eb2f96" },
  { type: "script", label: "脚本", color: "#13c2c2" },
];

export default function AgentEditorPage() {
  const params = useParams();
  const { data: agent } = useAgent(params.id as string);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [configDrawer, setConfigDrawer] = useState(false);
  const [selectedNode, setSelectedNode] = useState<any>(null);

  useEffect(() => {
    if (!agent?.workflow_json) return;
    const wf = agent.workflow_json as any;
    const wfNodes: Node[] = (wf.nodes || []).map((n: any, i: number) => ({
      id: n.id,
      type: "default",
      position: { x: (i % 3) * 280, y: Math.floor(i / 3) * 150 },
      data: {
        label: (
          <div style={{ textAlign: "center" }}>
            <Tag color={NODE_TYPES_PALETTE.find((t) => t.type === n.type)?.color}>{n.type}</Tag>
            <div style={{ marginTop: 4, fontWeight: 600 }}>{n.id}</div>
          </div>
        ),
      },
    }));

    const wfEdges: Edge[] = (wf.edges || []).map((e: any, i: number) => ({
      id: `e-${i}`,
      source: e.from,
      target: e.to,
      label: e.condition || undefined,
      animated: true,
    }));

    setNodes(wfNodes);
    setEdges(wfEdges);
  }, [agent]);

  const onConnect = useCallback(
    (connection: Connection) => setEdges((eds) => addEdge({ ...connection, animated: true }, eds)),
    [setEdges]
  );

  const onNodeClick = useCallback((_: any, node: Node) => {
    setSelectedNode(node);
    setConfigDrawer(true);
  }, []);

  const buildWorkflowJson = useCallback(() => {
    const wf = agent?.workflow_json as any;
    if (!wf) return wf;

    const updatedNodes = nodes.map((n) => {
      const orig = (wf.nodes || []).find((nd: any) => nd.id === n.id);
      return orig ? { ...orig, _position: n.position } : { id: n.id, type: "llm_call", config: {} };
    });

    const updatedEdges = edges.map((e) => ({
      from: e.source,
      to: e.target,
      condition: (e.label as string) || undefined,
    }));

    return { ...wf, nodes: updatedNodes, edges: updatedEdges };
  }, [agent, nodes, edges]);

  const handleSave = async () => {
    try {
      const updatedJson = buildWorkflowJson();
      await apiClient.put(`/api/builder/agents/${params.id}`, {
        workflow_json: updatedJson,
        changelog: "Updated via canvas editor",
      });
      message.success("保存成功");
    } catch (e: any) {
      message.error(e.message);
    }
  };

  return (
    <div style={{ height: "calc(100vh - 48px)" }}>
      <div style={{ display: "flex", justifyContent: "space-between", padding: "0 0 12px" }}>
        <Typography.Title level={4} style={{ margin: 0 }}>{agent?.name || "Agent"}</Typography.Title>
        <Space>
          <Button
            icon={<BugOutlined />}
            onClick={async () => {
              try {
                const wf = buildWorkflowJson();
                await apiClient.post(`/api/builder/agents/${params.id}/debug`, {
                  workflow_json: wf,
                  inputs: {},
                });
                message.success("调试任务已提交");
              } catch (e: any) {
                message.error(e.message || "调试运行失败");
              }
            }}
          >
            调试运行
          </Button>
          <Button type="primary" icon={<SaveOutlined />} onClick={handleSave}>保存</Button>
        </Space>
      </div>
      <div style={{ height: "calc(100% - 50px)", border: "1px solid #f0f0f0", borderRadius: 8 }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={onNodeClick}
          fitView
        >
          <Background />
          <Controls />
          <MiniMap />
          <Panel position="top-left">
            <Card size="small" title="节点类型" style={{ width: 160 }}>
              {NODE_TYPES_PALETTE.map((t) => (
                <Tag key={t.type} color={t.color} style={{ margin: "2px 4px", cursor: "grab" }}>
                  {t.label}
                </Tag>
              ))}
            </Card>
          </Panel>
        </ReactFlow>
      </div>

      <Drawer title={`配置: ${selectedNode?.id || ""}`} open={configDrawer} onClose={() => setConfigDrawer(false)} width={400}>
        <Form layout="vertical">
          <Form.Item label="模型"><Select options={[
            { value: "deepseek-chat", label: "DeepSeek Chat" },
            { value: "gpt-4o", label: "GPT-4o" },
            { value: "claude-sonnet", label: "Claude Sonnet" },
          ]} /></Form.Item>
          <Form.Item label="Temperature"><Input type="number" defaultValue="0" /></Form.Item>
          <Form.Item label="Max Tokens"><Input type="number" defaultValue="2000" /></Form.Item>
          <Form.Item label="Prompt 模板"><Input.TextArea rows={6} /></Form.Item>
          <Button type="primary" block>应用</Button>
        </Form>
      </Drawer>
    </div>
  );
}
