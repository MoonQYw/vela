"use client";

import React from "react";
import { Table, Button, Typography, Tag, Space } from "antd";
import { PlusOutlined, SyncOutlined } from "@ant-design/icons";
import { useRouter } from "next/navigation";
import { useDatasources } from "@chatbi/api-client";

export default function DatasourcesPage() {
  const router = useRouter();
  const { data, isLoading } = useDatasources();

  const columns = [
    { title: "名称", dataIndex: "name", key: "name" },
    { title: "类型", dataIndex: "db_type", key: "db_type", render: (v: string) => <Tag>{v}</Tag> },
    { title: "状态", dataIndex: "status", key: "status", render: (v: string) => <Tag color={v === "active" ? "green" : "default"}>{v}</Tag> },
    { title: "创建时间", dataIndex: "created_at", key: "created_at", render: (v: string) => new Date(v).toLocaleDateString("zh-CN") },
    {
      title: "操作", key: "actions",
      render: (_: unknown, record: any) => (
        <Space>
          <Button size="small" onClick={() => router.push(`/datasources/${record.id}`)}>详情</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>数据源管理</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => router.push("/datasources/new")}>新增数据源</Button>
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" pagination={{ total: data?.total }} />
    </div>
  );
}
