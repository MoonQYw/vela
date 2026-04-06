"use client";

import React from "react";
import { Table, Button, Typography, Modal, Form, Input, message } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { useSQLExamples, apiClient } from "@chatbi/api-client";

export default function SQLExamplesPage() {
  const { data, isLoading, refetch } = useSQLExamples();
  const [open, setOpen] = React.useState(false);
  const [form] = Form.useForm();

  const handleCreate = async () => {
    const values = await form.validateFields();
    await apiClient.post("/api/builder/sql-examples", values);
    message.success("创建成功");
    setOpen(false);
    form.resetFields();
    refetch();
  };

  const columns = [
    { title: "问题", dataIndex: "question", key: "q", ellipsis: true },
    { title: "SQL", dataIndex: "sql", key: "sql", ellipsis: true },
    { title: "说明", dataIndex: "explanation", key: "exp", ellipsis: true },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>SQL 样例管理</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>新增样例</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
      <Modal title="新增 SQL 样例" open={open} onOk={handleCreate} onCancel={() => setOpen(false)} width={600}>
        <Form form={form} layout="vertical">
          <Form.Item name="question" label="问题" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="sql" label="SQL" rules={[{ required: true }]}><Input.TextArea rows={4} style={{ fontFamily: "monospace" }} /></Form.Item>
          <Form.Item name="explanation" label="说明"><Input.TextArea rows={2} /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
