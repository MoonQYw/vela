"use client";

import React from "react";
import { Table, Button, Typography, Modal, Form, Input, message } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { usePolicies, apiClient } from "@chatbi/api-client";

export default function PoliciesPage() {
  const { data, isLoading, refetch } = usePolicies();
  const [open, setOpen] = React.useState(false);
  const [form] = Form.useForm();

  const handleCreate = async () => {
    const values = await form.validateFields();
    try {
      const rules = JSON.parse(values.rules);
      await apiClient.post("/api/admin/policies", { name: values.name, rules });
      message.success("创建成功");
      setOpen(false);
      form.resetFields();
      refetch();
    } catch {
      message.error("规则 JSON 格式错误");
    }
  };

  const columns = [
    { title: "策略名称", dataIndex: "name", key: "name" },
    { title: "规则概要", key: "rules", render: (_: unknown, r: any) => JSON.stringify(r.rules).slice(0, 80) + "..." },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>数据策略</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>新建策略</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
      <Modal title="新建数据策略" open={open} onOk={handleCreate} onCancel={() => setOpen(false)} width={600}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="策略名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="rules" label="规则 (JSON)" rules={[{ required: true }]}>
            <Input.TextArea rows={10} style={{ fontFamily: "monospace" }} placeholder='{"row_filters": {}, "column_masks": {}, "semantic_layer_scope": {}}' />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
