"use client";

import React from "react";
import { Table, Button, Typography, Modal, Form, Input, Switch, Card, message } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { useRoles, apiClient } from "@chatbi/api-client";

const ALL_PERMISSIONS = [
  "manage_users", "manage_roles", "manage_datasources", "semantic_layer",
  "create_agent", "edit_prompt", "manage_knowledge", "manage_metadata",
  "manage_sql_examples", "publish_agent", "run_evaluation", "view_audit",
  "chat", "favorites", "dashboard", "export",
];

export default function RolesPage() {
  const { data, isLoading, refetch } = useRoles();
  const [open, setOpen] = React.useState(false);
  const [form] = Form.useForm();
  const [perms, setPerms] = React.useState<Record<string, boolean>>({});

  const handleCreate = async () => {
    const values = await form.validateFields();
    await apiClient.post("/api/admin/roles", { name: values.name, permissions: perms });
    message.success("创建成功");
    setOpen(false);
    form.resetFields();
    setPerms({});
    refetch();
  };

  const columns = [
    { title: "角色名", dataIndex: "name", key: "name" },
    { title: "权限数", key: "perm_count", render: (_: unknown, r: any) => Object.values(r.permissions || {}).filter(Boolean).length },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>角色权限</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>新建角色</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
      <Modal title="新建角色" open={open} onOk={handleCreate} onCancel={() => setOpen(false)} width={500}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="角色名" rules={[{ required: true }]}><Input /></Form.Item>
        </Form>
        <Card size="small" title="权限配置">
          {ALL_PERMISSIONS.map((p) => (
            <div key={p} style={{ display: "flex", justifyContent: "space-between", padding: "4px 0" }}>
              <span>{p}</span>
              <Switch size="small" checked={perms[p] || false} onChange={(v) => setPerms({ ...perms, [p]: v })} />
            </div>
          ))}
        </Card>
      </Modal>
    </div>
  );
}
