"use client";

import React, { useState, useCallback } from "react";
import { Card, Tag, Descriptions, Button, Space, Input, Select, InputNumber } from "antd";
import { CheckOutlined, EditOutlined, CloseOutlined, PlusOutlined, DeleteOutlined } from "@ant-design/icons";

export interface CanonicalText {
  intent: string;
  metrics: string[];
  dimensions: string[];
  filters: Array<{ field: string; op: string; value: unknown }>;
  sort?: { field: string; direction: "asc" | "desc" } | null;
  limit?: number | null;
}

export interface CanonicalTextEditorProps {
  value: CanonicalText;
  onConfirm?: (edited: CanonicalText) => void;
  onEdit?: (edited: CanonicalText) => void;
  readonly?: boolean;
}

export const CanonicalTextEditor: React.FC<CanonicalTextEditorProps> = ({
  value,
  onConfirm,
  onEdit,
  readonly = false,
}) => {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<CanonicalText>(value);

  const startEdit = useCallback(() => {
    setDraft({ ...value, filters: value.filters.map((f) => ({ ...f })) });
    setEditing(true);
  }, [value]);

  const cancelEdit = useCallback(() => {
    setEditing(false);
  }, []);

  const confirmEdit = useCallback(() => {
    setEditing(false);
    onConfirm?.(draft);
  }, [draft, onConfirm]);

  const updateFilter = useCallback((idx: number, key: string, val: unknown) => {
    setDraft((prev) => {
      const filters = [...prev.filters];
      filters[idx] = { ...filters[idx], [key]: val };
      return { ...prev, filters };
    });
  }, []);

  const removeFilter = useCallback((idx: number) => {
    setDraft((prev) => ({
      ...prev,
      filters: prev.filters.filter((_, i) => i !== idx),
    }));
  }, []);

  const addFilter = useCallback(() => {
    setDraft((prev) => ({
      ...prev,
      filters: [...prev.filters, { field: "", op: "=", value: "" }],
    }));
  }, []);

  if (editing) {
    return (
      <Card
        size="small"
        title="修改查询意图"
        extra={
          <Space>
            <Button size="small" icon={<CloseOutlined />} onClick={cancelEdit}>
              取消
            </Button>
            <Button size="small" type="primary" icon={<CheckOutlined />} onClick={confirmEdit}>
              确认并重新查询
            </Button>
          </Space>
        }
      >
        <div style={{ marginBottom: 12 }}>
          <label style={{ fontWeight: 500, marginRight: 8 }}>指标:</label>
          <Select
            mode="tags"
            style={{ width: "100%" }}
            value={draft.metrics}
            onChange={(v) => setDraft((prev) => ({ ...prev, metrics: v }))}
            placeholder="输入指标名称"
          />
        </div>
        <div style={{ marginBottom: 12 }}>
          <label style={{ fontWeight: 500, marginRight: 8 }}>维度:</label>
          <Select
            mode="tags"
            style={{ width: "100%" }}
            value={draft.dimensions}
            onChange={(v) => setDraft((prev) => ({ ...prev, dimensions: v }))}
            placeholder="输入维度名称"
          />
        </div>
        <div style={{ marginBottom: 12 }}>
          <label style={{ fontWeight: 500, marginRight: 8 }}>过滤条件:</label>
          {draft.filters.map((f, i) => (
            <div key={i} style={{ display: "flex", gap: 8, marginBottom: 4 }}>
              <Input
                size="small"
                placeholder="字段"
                value={f.field}
                onChange={(e) => updateFilter(i, "field", e.target.value)}
                style={{ width: 120 }}
              />
              <Select
                size="small"
                value={f.op}
                onChange={(v) => updateFilter(i, "op", v)}
                style={{ width: 80 }}
                options={[
                  { label: "=", value: "=" },
                  { label: "!=", value: "!=" },
                  { label: ">", value: ">" },
                  { label: "<", value: "<" },
                  { label: ">=", value: ">=" },
                  { label: "<=", value: "<=" },
                  { label: "range", value: "range" },
                  { label: "in", value: "in" },
                ]}
              />
              <Input
                size="small"
                placeholder="值"
                value={String(f.value)}
                onChange={(e) => updateFilter(i, "value", e.target.value)}
                style={{ flex: 1 }}
              />
              <Button size="small" icon={<DeleteOutlined />} onClick={() => removeFilter(i)} danger />
            </div>
          ))}
          <Button size="small" icon={<PlusOutlined />} onClick={addFilter} type="dashed">
            添加过滤条件
          </Button>
        </div>
        <div>
          <label style={{ fontWeight: 500, marginRight: 8 }}>限制行数:</label>
          <InputNumber
            size="small"
            min={1}
            max={100000}
            value={draft.limit}
            onChange={(v) => setDraft((prev) => ({ ...prev, limit: v }))}
            placeholder="不限制"
          />
        </div>
      </Card>
    );
  }

  return (
    <Card
      size="small"
      title="查询意图确认"
      extra={
        !readonly && (
          <Space>
            <Button size="small" icon={<EditOutlined />} onClick={startEdit}>
              修改
            </Button>
            <Button size="small" type="primary" icon={<CheckOutlined />} onClick={() => onConfirm?.(value)}>
              确认
            </Button>
          </Space>
        )
      }
    >
      <Descriptions column={1} size="small">
        <Descriptions.Item label="意图">
          <Tag color="blue">{value.intent}</Tag>
        </Descriptions.Item>
        <Descriptions.Item label="指标">
          {value.metrics.map((m) => (
            <Tag key={m} color="green">{m}</Tag>
          ))}
        </Descriptions.Item>
        <Descriptions.Item label="维度">
          {value.dimensions.map((d) => (
            <Tag key={d} color="orange">{d}</Tag>
          ))}
        </Descriptions.Item>
        <Descriptions.Item label="过滤条件">
          {value.filters.map((f, i) => (
            <Tag key={i}>
              {f.field} {f.op} {String(f.value)}
            </Tag>
          ))}
        </Descriptions.Item>
        {value.sort && (
          <Descriptions.Item label="排序">
            {value.sort.field} {value.sort.direction}
          </Descriptions.Item>
        )}
        {value.limit && (
          <Descriptions.Item label="限制">{value.limit} 条</Descriptions.Item>
        )}
      </Descriptions>
    </Card>
  );
};
