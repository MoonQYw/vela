"use client";

import React from "react";
import { Card, Form, Input, Select, Button, Typography, message } from "antd";
import { useRouter } from "next/navigation";
import { useCreateDatasource } from "@chatbi/api-client";

export default function NewDatasourcePage() {
  const router = useRouter();
  const create = useCreateDatasource();

  const onFinish = async (values: any) => {
    try {
      await create.mutateAsync({
        name: values.name,
        db_type: values.db_type,
        connection_config: { url: values.url, ...values },
      });
      message.success("数据源创建成功");
      router.push("/datasources");
    } catch (e: any) {
      message.error(e.message);
    }
  };

  return (
    <div style={{ maxWidth: 600 }}>
      <Typography.Title level={4}>新增数据源</Typography.Title>
      <Card>
        <Form layout="vertical" onFinish={onFinish}>
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input placeholder="业务数据库" />
          </Form.Item>
          <Form.Item name="db_type" label="数据库类型" rules={[{ required: true }]}>
            <Select options={[
              { value: "postgresql", label: "PostgreSQL" },
              { value: "mysql", label: "MySQL" },
              { value: "clickhouse", label: "ClickHouse" },
              { value: "duckdb", label: "DuckDB" },
            ]} />
          </Form.Item>
          <Form.Item name="url" label="连接 URL" rules={[{ required: true }]}>
            <Input placeholder="postgresql+asyncpg://user:pass@host:5432/db" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={create.isPending}>创建</Button>
            <Button style={{ marginLeft: 8 }} onClick={() => router.back()}>取消</Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
