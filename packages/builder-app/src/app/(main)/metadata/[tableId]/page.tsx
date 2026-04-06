"use client";

import React from "react";
import { Card, Typography, Form, Input, Table, Button, message } from "antd";
import { useParams } from "next/navigation";
import { apiClient } from "@chatbi/api-client";

export default function TableDetailPage() {
  const params = useParams();
  const [table, setTable] = React.useState<any>(null);
  const [columns, setColumns] = React.useState<any[]>([]);

  React.useEffect(() => {
    apiClient.get(`/api/builder/metadata/tables/${params.tableId}/columns`).then((res: any) => setColumns(res));
  }, [params.tableId]);

  const handleUpdateColumn = async (colId: string, description: string) => {
    await apiClient.put(`/api/builder/metadata/columns/${colId}`, { description });
    message.success("已更新");
  };

  const tableColumns = [
    { title: "列名", dataIndex: "column_name", key: "column_name" },
    { title: "类型", dataIndex: "data_type", key: "data_type" },
    {
      title: "描述", dataIndex: "description", key: "description",
      render: (v: string, record: any) => (
        <Input
          defaultValue={v}
          placeholder="输入业务描述..."
          onBlur={(e) => handleUpdateColumn(record.id, e.target.value)}
        />
      ),
    },
    { title: "主键", dataIndex: "is_primary_key", key: "pk", render: (v: boolean) => v ? "是" : "" },
  ];

  return (
    <div style={{ maxWidth: 900 }}>
      <Typography.Title level={4}>表字段管理</Typography.Title>
      <Card>
        <Table columns={tableColumns} dataSource={columns} rowKey="id" pagination={false} />
      </Card>
    </div>
  );
}
