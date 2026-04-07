"use client";

import React, { useState } from "react";
import { Table, Button, Typography, Tag, Modal, Form, Input, Space, message } from "antd";
import { PlusOutlined, StarOutlined, StarFilled, SendOutlined } from "@ant-design/icons";
import { useRouter } from "next/navigation";
import { useAgents, useCreateAgent, useSetDefaultAgent, usePublishAgent } from "@vela/api-client";

const buildDefaultWorkflow = (name: string) => ({
  workflow_id: `wf_${Date.now()}`,
  version: 1,
  name,
  global_variables: { default_model: "deepseek-chat" },
  nodes: [],
  edges: [],
});

export default function AgentsPage() {
  const router = useRouter();
  const { data, isLoading } = useAgents();
  const createAgent = useCreateAgent();
  const setDefault = useSetDefaultAgent();
  const publishAgent = usePublishAgent();
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();

  const handlePublish = async (agentId: string) => {
    try {
      const res = await publishAgent.mutateAsync(agentId);
      message.success(`发布成功，当前版本 v${res.published_version}`);
    } catch (e: any) {
      message.error(e?.message || "发布失败");
    }
  };

  const handleCreate = async () => {
    try {
      const values = await form.validateFields();
      const result = await createAgent.mutateAsync({
        name: values.name,
        description: values.description || undefined,
        agent_type: "pipeline",
        workflow_json: buildDefaultWorkflow(values.name),
      });
      message.success("Agent 创建成功");
      setModalOpen(false);
      form.resetFields();
      router.push(`/agents/${result.id}`);
    } catch (e: any) {
      if (e?.errorFields) return;
      message.error(e?.message || "创建失败");
    }
  };

  const handleSetDefault = async (agentId: string) => {
    try {
      await setDefault.mutateAsync(agentId);
      message.success("已设为默认 Agent");
    } catch (e: any) {
      message.error(e?.message || "操作失败");
    }
  };

  const columns = [
    {
      title: "名称", dataIndex: "name", key: "name",
      render: (v: string, record: any) => (
        <Space>
          {v}
          {record.is_default && <Tag color="gold">默认</Tag>}
        </Space>
      ),
    },
    { title: "状态", dataIndex: "status", key: "status", render: (v: string) => <Tag color={v === "published" ? "green" : "blue"}>{v}</Tag> },
    { title: "版本", dataIndex: "published_version", key: "ver", render: (v: number | null) => v ? `v${v}` : "-" },
    {
      title: "操作", key: "actions", width: 280,
      render: (_: unknown, record: any) => (
        <Space size={4}>
          <Button size="small" onClick={() => router.push(`/agents/${record.id}`)}>编辑</Button>
          <Button
            size="small"
            type="primary"
            ghost
            icon={<SendOutlined />}
            onClick={() => handlePublish(record.id)}
            loading={publishAgent.isPending}
          >
            发布
          </Button>
          {!record.is_default && (
            <Button
              size="small"
              type="text"
              icon={<StarOutlined />}
              onClick={() => handleSetDefault(record.id)}
              loading={setDefault.isPending}
            >
              设为默认
            </Button>
          )}
          {record.is_default && (
            <Button size="small" type="text" icon={<StarFilled style={{ color: "#faad14" }} />} disabled>
              默认
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>Agent 编排</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>新建 Agent</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />

      <Modal
        title="新建 Agent"
        open={modalOpen}
        onOk={handleCreate}
        onCancel={() => { setModalOpen(false); form.resetFields(); }}
        confirmLoading={createAgent.isPending}
        okText="创建"
        cancelText="取消"
      >
        <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="name" label="名称" rules={[{ required: true, message: "请输入 Agent 名称" }]}>
            <Input placeholder="例：智能数据分析 Agent" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={3} placeholder="描述该 Agent 的用途" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
