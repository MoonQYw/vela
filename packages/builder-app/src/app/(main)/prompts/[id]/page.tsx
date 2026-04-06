"use client";

import React from "react";
import { Card, Typography, Input, Button, Space, message } from "antd";
import { SaveOutlined } from "@ant-design/icons";
import { useParams } from "next/navigation";
import { apiClient } from "@chatbi/api-client";

export default function PromptEditorPage() {
  const params = useParams();
  const [prompt, setPrompt] = React.useState<any>(null);
  const [template, setTemplate] = React.useState("");

  React.useEffect(() => {
    apiClient.get(`/api/builder/prompts/${params.id}`).then((res: any) => {
      setPrompt(res);
      setTemplate(res.template);
    });
  }, [params.id]);

  const handleSave = async () => {
    await apiClient.put(`/api/builder/prompts/${params.id}`, { template });
    message.success("保存成功");
  };

  return (
    <div style={{ maxWidth: 900 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Typography.Title level={4} style={{ margin: 0 }}>{prompt?.name || "Prompt"}</Typography.Title>
        <Button type="primary" icon={<SaveOutlined />} onClick={handleSave}>保存</Button>
      </div>
      <Card>
        <Input.TextArea
          value={template}
          onChange={(e) => setTemplate(e.target.value)}
          rows={20}
          style={{ fontFamily: "monospace", fontSize: 13 }}
          placeholder="在此编辑 Prompt 模板，支持 Jinja2 语法..."
        />
      </Card>
    </div>
  );
}
