"use client";

import React from "react";
import { Typography } from "antd";

const { Text } = Typography;

export interface SQLViewerProps {
  sql: string;
  title?: string;
}

export const SQLViewer: React.FC<SQLViewerProps> = ({
  sql,
  title = "Generated SQL",
}) => {
  return (
    <div style={{ margin: "8px 0" }}>
      {title && (
        <Text type="secondary" style={{ fontSize: 12, marginBottom: 4, display: "block" }}>
          {title}
        </Text>
      )}
      <pre
        style={{
          background: "#1e1e1e",
          color: "#d4d4d4",
          padding: 16,
          borderRadius: 8,
          fontSize: 13,
          lineHeight: 1.6,
          overflow: "auto",
          maxHeight: 300,
          margin: 0,
        }}
      >
        <code>{sql}</code>
      </pre>
    </div>
  );
};
