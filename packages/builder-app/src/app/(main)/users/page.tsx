"use client";

import React from "react";
import { Table, Button, Typography, Modal, Form, Input, Tag, message } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { useUsers, apiClient } from "@chatbi/api-client";

export default function UsersPage() {
  const { data, isLoading, refetch } = useUsers();
  const [open, setOpen] = React.useState(false);
  const [form] = Form.useForm();

  const handleCreate = async () => {
    const values = await form.validateFields();
    await apiClient.post("/api/admin/users", values);
    message.success("创建成功");
    setOpen(false);
    form.resetFields();
    refetch();
  };

  const columns = [
    { title: "邮箱", dataIndex: "email", key: "email" },
    { title: "姓名", dataIndex: "name", key: "name" },
    { title: "状态", dataIndex: "status", key: "status", render: (v: string) => <Tag color={v === "active" ? "green" : "red"}>{v}</Tag> },
    { title: "创建时间", dataIndex: "created_at", key: "created_at", render: (v: string) => new Date(v).toLocaleDateString("zh-CN") },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>用户管理</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>新增用户</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
      <Modal title="新增用户" open={open} onOk={handleCreate} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="email" label="邮箱" rules={[{ required: true, type: "email" }]}><Input /></Form.Item>
          <Form.Item name="name" label="姓名" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true, min: 6 }]}><Input.Password /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
