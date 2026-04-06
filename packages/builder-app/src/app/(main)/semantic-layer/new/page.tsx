"use client";

import React from "react";
import { Card, Form, Input, Select, Button, Typography, message } from "antd";
import { useRouter } from "next/navigation";
import { apiClient, useDatasources } from "@chatbi/api-client";

export default function NewSemanticModelPage() {
  const router = useRouter();
  const { data: dsData } = useDatasources();
  const [loading, setLoading] = React.useState(false);

  const onFinish = async (values: any) => {
    setLoading(true);
    try {
      const res: any = await apiClient.post("/api/builder/semantic-layer", {
        name: values.name,
        description: values.description,
        datasource_id: values.datasource_id,
        model_json: { models: [], metrics: [], relationships: [], dimension_hierarchies: [] },
      });
      message.success("创建成功");
      router.push(`/semantic-layer/${res.id}`);
    } catch (e: any) {
      message.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 600 }}>
      <Typography.Title level={4}>新建语义模型</Typography.Title>
      <Card>
        <Form layout="vertical" onFinish={onFinish}>
          <Form.Item name="name" label="模型名称" rules={[{ required: true }]}>
            <Input placeholder="业务主模型" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="datasource_id" label="关联数据源" rules={[{ required: true }]}>
            <Select
              options={(dsData?.items ?? []).map((d: any) => ({ value: d.id, label: d.name }))}
              placeholder="选择数据源"
            />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading}>创建</Button>
            <Button style={{ marginLeft: 8 }} onClick={() => router.back()}>取消</Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
