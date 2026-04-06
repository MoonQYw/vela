"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Card, Typography, Button, Space, Drawer, Form, Input, Select, message, Tag } from "antd";
import { SaveOutlined, PlusOutlined } from "@ant-design/icons";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  addEdge,
  type Connection,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useParams } from "next/navigation";
import { apiClient, useSemanticModel } from "@chatbi/api-client";

export default function SemanticLayerEditorPage() {
  const params = useParams();
  const { data: model } = useSemanticModel(params.id as string);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [metricDrawer, setMetricDrawer] = useState(false);

  useEffect(() => {
    if (!model?.model_json) return;
    const mj = model.model_json as any;
    const modelNodes: Node[] = (mj.models || []).map((m: any, i: number) => ({
      id: m.name,
      type: "default",
      position: { x: i * 300, y: 100 },
      data: {
        label: (
          <div style={{ textAlign: "left", fontSize: 12 }}>
            <strong>{m.name}</strong>
            <div style={{ color: "#888", fontSize: 11 }}>{m.description}</div>
            <div style={{ marginTop: 4 }}>
              {(m.columns || []).map((c: any) => (
                <div key={c.name}>
                  <Tag style={{ fontSize: 10 }}>{c.name}</Tag>
                  <span style={{ fontSize: 10, color: "#aaa" }}>{c.type}</span>
                </div>
              ))}
            </div>
          </div>
        ),
      },
    }));

    const relEdges: Edge[] = (mj.relationships || []).map((r: any, i: number) => ({
      id: `rel-${i}`,
      source: r.from?.model || r.from_model,
      target: r.to?.model || r.to_model,
      label: r.join_type || "JOIN",
      animated: true,
    }));

    setNodes(modelNodes);
    setEdges(relEdges);
  }, [model]);

  const onConnect = useCallback(
    (connection: Connection) => setEdges((eds) => addEdge({ ...connection, animated: true }, eds)),
    [setEdges]
  );

  const buildModelJson = useCallback(() => {
    const mj = model?.model_json as any;
    if (!mj) return mj;

    const updatedModels = (mj.models || []).map((m: any) => {
      const node = nodes.find((n) => n.id === m.name);
      return node ? { ...m, _position: node.position } : m;
    });

    const updatedRelationships = edges.map((e) => {
      const orig = (mj.relationships || []).find(
        (r: any, i: number) =>
          (r.from?.model || r.from_model) === e.source &&
          (r.to?.model || r.to_model) === e.target
      );
      return (
        orig || {
          from: { model: e.source, column: "" },
          to: { model: e.target, column: "" },
          join_type: (e.label as string) || "JOIN",
        }
      );
    });

    return { ...mj, models: updatedModels, relationships: updatedRelationships };
  }, [model, nodes, edges]);

  const handleSave = async () => {
    try {
      const updatedJson = buildModelJson();
      await apiClient.put(`/api/builder/semantic-layer/${params.id}`, {
        model_json: updatedJson,
        changelog: "Updated via visual editor",
      });
      message.success("保存成功");
    } catch (e: any) {
      message.error(e.message);
    }
  };

  return (
    <div style={{ height: "calc(100vh - 48px)" }}>
      <div style={{ display: "flex", justifyContent: "space-between", padding: "0 0 12px" }}>
        <Typography.Title level={4} style={{ margin: 0 }}>
          {model?.name || "语义模型"} <Tag>v{model?.current_version}</Tag>
        </Typography.Title>
        <Space>
          <Button icon={<PlusOutlined />} onClick={() => setMetricDrawer(true)}>添加指标</Button>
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
          fitView
        >
          <Background />
          <Controls />
          <MiniMap />
        </ReactFlow>
      </div>

      <Drawer title="添加指标" open={metricDrawer} onClose={() => setMetricDrawer(false)}>
        <Form layout="vertical">
          <Form.Item label="指标名称"><Input placeholder="total_revenue" /></Form.Item>
          <Form.Item label="显示名称"><Input placeholder="总营收" /></Form.Item>
          <Form.Item label="SQL 表达式"><Input placeholder="SUM(orders.amount)" /></Form.Item>
          <Form.Item label="同义词"><Select mode="tags" placeholder="营收, 收入, revenue" /></Form.Item>
          <Button type="primary" block>添加</Button>
        </Form>
      </Drawer>
    </div>
  );
}
