"use client";

import React from "react";
import { Card, Typography, Descriptions, Button, Space, message } from "antd";
import { SyncOutlined, ApiOutlined } from "@ant-design/icons";
import { useParams } from "next/navigation";
import { apiClient } from "@chatbi/api-client";

export default function DatasourceDetailPage() {
  const params = useParams();
  const [ds, setDs] = React.useState<any>(null);
  const [syncing, setSyncing] = React.useState(false);

  React.useEffect(() => {
    apiClient.get(`/api/builder/datasources/${params.id}`).then(setDs);
  }, [params.id]);

  const handleSync = async () => {
    setSyncing(true);
    try {
      const res: any = await apiClient.post(`/api/builder/datasources/${params.id}/sync-schema`);
      message.success(`同步完成，共 ${res.synced_tables} 张表`);
    } catch (e: any) {
      message.error(e.message);
    } finally {
      setSyncing(false);
    }
  };

  const handleTest = async () => {
    try {
      const res: any = await apiClient.post(`/api/builder/datasources/${params.id}/test`);
      if (res.status === "success") message.success("连接成功");
      else message.error(res.message);
    } catch (e: any) {
      message.error(e.message);
    }
  };

  if (!ds) return null;

  return (
    <div style={{ maxWidth: 800 }}>
      <Typography.Title level={4}>{ds.name}</Typography.Title>
      <Card>
        <Descriptions column={1}>
          <Descriptions.Item label="类型">{ds.db_type}</Descriptions.Item>
          <Descriptions.Item label="状态">{ds.status}</Descriptions.Item>
          <Descriptions.Item label="连接配置">{JSON.stringify(ds.connection_config)}</Descriptions.Item>
        </Descriptions>
        <Space style={{ marginTop: 16 }}>
          <Button icon={<ApiOutlined />} onClick={handleTest}>测试连接</Button>
          <Button type="primary" icon={<SyncOutlined />} loading={syncing} onClick={handleSync}>同步 Schema</Button>
        </Space>
      </Card>
    </div>
  );
}
