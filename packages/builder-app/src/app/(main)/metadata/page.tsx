"use client";

import React from "react";
import { Table, Typography, Input, Tag } from "antd";
import { useRouter } from "next/navigation";
import { useTableMetadata } from "@chatbi/api-client";

export default function MetadataPage() {
  const router = useRouter();
  const [dsId] = React.useState<string | undefined>(undefined);
  const { data, isLoading } = useTableMetadata(dsId || "all");

  const columns = [
    { title: "表名", dataIndex: "table_name", key: "table_name" },
    { title: "描述", dataIndex: "description", key: "description", render: (v: string) => v || <Tag color="orange">待补充</Tag> },
    {
      title: "操作", key: "actions",
      render: (_: unknown, record: any) => (
        <a onClick={() => router.push(`/metadata/${record.id}`)}>编辑</a>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>元数据管理</Typography.Title>
        <Input.Search placeholder="搜索表名..." style={{ width: 300 }} />
      </div>
      <Table columns={columns} dataSource={data?.items ?? []} loading={isLoading} rowKey="id" />
    </div>
  );
}
