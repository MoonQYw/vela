"use client";

import React from "react";
import { Table, Button, Typography, Tag, Space } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { useRouter } from "next/navigation";
import { useSemanticModels } from "@chatbi/api-client";

export default function SemanticLayerPage() {
  const router = useRouter();
  const { data, isLoading } = useSemanticModels();

  const columns = [
    { title: "名称", dataIndex: "name", key: "name" },
    { title: "版本", dataIndex: "current_version", key: "ver", render: (v: number) => `v${v}` },
    { title: "状态", dataIndex: "status", key: "status", render: (v: string) => <Tag color={v === "published" ? "green" : "blue"}>{v}</Tag> },
    { title: "更新时间", dataIndex: "updated_at", key: "updated_at", render: (v: string) => new Date(v).toLocaleString("zh-CN") },
    {
      title: "操作", key: "actions",
      render: (_: unknown, record: any) => (
        <Button size="small" onClick={() => router.push(`/semantic-layer/${record.id}`)}>编辑</Button>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>语义层建模</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => router.push("/semantic-layer/new")}>新建模型</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
    </div>
  );
}
