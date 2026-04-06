"use client";

import React, { useMemo } from "react";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";

export interface DataTableProps {
  columns: string[];
  rows: Record<string, unknown>[];
  loading?: boolean;
  pageSize?: number;
}

export const DataTable: React.FC<DataTableProps> = ({
  columns,
  rows,
  loading = false,
  pageSize = 20,
}) => {
  const antdColumns: ColumnsType<Record<string, unknown>> = useMemo(
    () =>
      columns.map((col) => ({
        title: col,
        dataIndex: col,
        key: col,
        sorter: (a: Record<string, unknown>, b: Record<string, unknown>) => {
          const va = a[col];
          const vb = b[col];
          if (typeof va === "number" && typeof vb === "number") return va - vb;
          return String(va ?? "").localeCompare(String(vb ?? ""));
        },
        ellipsis: true,
        render: (v: unknown) => (v === null || v === undefined ? "-" : String(v)),
      })),
    [columns]
  );

  return (
    <Table
      columns={antdColumns}
      dataSource={rows.map((r, i) => ({ ...r, key: i }))}
      loading={loading}
      size="small"
      scroll={{ x: "max-content" }}
      pagination={{ pageSize, showSizeChanger: true, showTotal: (t) => `共 ${t} 条` }}
    />
  );
};
