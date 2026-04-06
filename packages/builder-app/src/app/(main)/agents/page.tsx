"use client";

import React from "react";
import { Table, Button, Typography, Tag } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { useRouter } from "next/navigation";
import { useAgents } from "@chatbi/api-client";

export default function AgentsPage() {
  const router = useRouter();
  const { data, isLoading } = useAgents();

  const columns = [
    { title: "名称", dataIndex: "name", key: "name" },
    { title: "类型", dataIndex: "agent_type", key: "type", render: (v: string) => <Tag>{v}</Tag> },
    { title: "状态", dataIndex: "status", key: "status", render: (v: string) => <Tag color={v === "published" ? "green" : "blue"}>{v}</Tag> },
    { title: "版本", dataIndex: "published_version", key: "ver", render: (v: number | null) => v ? `v${v}` : "-" },
    {
      title: "操作", key: "actions",
      render: (_: unknown, record: any) => (
        <Button size="small" onClick={() => router.push(`/agents/${record.id}`)}>编辑</Button>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>Agent 编排</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />}>新建 Agent</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
    </div>
  );
}
