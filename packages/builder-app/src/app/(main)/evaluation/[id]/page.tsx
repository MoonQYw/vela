"use client";

import React from "react";
import { Card, Typography, Table, Button, Modal, Form, Input, message } from "antd";
import { PlusOutlined, PlayCircleOutlined } from "@ant-design/icons";
import { useParams } from "next/navigation";
import { apiClient, useEvaluationRuns } from "@chatbi/api-client";

export default function EvaluationDetailPage() {
  const params = useParams();
  const [cases, setCases] = React.useState<any[]>([]);
  const { data: runsData } = useEvaluationRuns(params.id as string);
  const [open, setOpen] = React.useState(false);
  const [form] = Form.useForm();

  React.useEffect(() => {
    apiClient.get(`/api/builder/evaluation/sets/${params.id}/cases`).then((res: any) => setCases(res));
  }, [params.id]);

  const handleAddCase = async () => {
    const values = await form.validateFields();
    await apiClient.post(`/api/builder/evaluation/sets/${params.id}/cases`, values);
    message.success("添加成功");
    setOpen(false);
    form.resetFields();
    apiClient.get(`/api/builder/evaluation/sets/${params.id}/cases`).then((res: any) => setCases(res));
  };

  const caseColumns = [
    { title: "问题", dataIndex: "question", key: "q", ellipsis: true },
    { title: "标准 SQL", dataIndex: "gold_sql", key: "sql", ellipsis: true },
    { title: "标签", dataIndex: "tags", key: "tags", render: (v: string[]) => v?.join(", ") || "-" },
  ];

  return (
    <div>
      <Typography.Title level={4}>评测集详情</Typography.Title>
      <Card title="评测用例" extra={<Button icon={<PlusOutlined />} onClick={() => setOpen(true)}>添加用例</Button>}>
        <Table columns={caseColumns} dataSource={cases} rowKey="id" size="small" />
      </Card>

      <Card title="运行记录" style={{ marginTop: 16 }} extra={<Button type="primary" icon={<PlayCircleOutlined />}>运行评测</Button>}>
        <Table
          columns={[
            { title: "Agent", dataIndex: "agent_id", key: "agent" },
            { title: "状态", dataIndex: "status", key: "status" },
            { title: "指标", dataIndex: "metrics", key: "metrics", render: (v: any) => JSON.stringify(v) },
          ]}
          dataSource={runsData?.items ?? []}
          rowKey="id"
          size="small"
        />
      </Card>

      <Modal title="添加评测用例" open={open} onOk={handleAddCase} onCancel={() => setOpen(false)} width={600}>
        <Form form={form} layout="vertical">
          <Form.Item name="question" label="问题" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="gold_sql" label="标准 SQL" rules={[{ required: true }]}><Input.TextArea rows={3} style={{ fontFamily: "monospace" }} /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
