"use client";

import React from "react";
import { Table, Button, Typography, Modal, Form, Input, message } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { useRouter } from "next/navigation";
import { usePromptTemplates, apiClient } from "@chatbi/api-client";

export default function PromptsPage() {
  const router = useRouter();
  const { data, isLoading, refetch } = usePromptTemplates();
  const [open, setOpen] = React.useState(false);
  const [form] = Form.useForm();

  const handleCreate = async () => {
    const values = await form.validateFields();
    await apiClient.post("/api/builder/prompts", values);
    message.success("创建成功");
    setOpen(false);
    form.resetFields();
    refetch();
  };

  const columns = [
    { title: "名称", dataIndex: "name", key: "name" },
    { title: "版本", dataIndex: "current_version", key: "ver", render: (v: number) => `v${v}` },
    { title: "创建时间", dataIndex: "created_at", key: "created_at", render: (v: string) => new Date(v).toLocaleDateString("zh-CN") },
    {
      title: "操作", key: "actions",
      render: (_: unknown, record: any) => (
        <Button size="small" onClick={() => router.push(`/prompts/${record.id}`)}>编辑</Button>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>Prompt 管理</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>新建 Prompt</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
      <Modal title="新建 Prompt" open={open} onOk={handleCreate} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="template" label="模板" rules={[{ required: true }]}><Input.TextArea rows={8} placeholder="支持 Jinja2 语法 {{ variable }}" /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
