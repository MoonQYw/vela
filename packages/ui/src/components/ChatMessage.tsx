"use client";

import React from "react";
import { Avatar, Typography } from "antd";
import { UserOutlined, RobotOutlined } from "@ant-design/icons";

const { Text, Paragraph } = Typography;

export interface ChatMessageProps {
  role: "user" | "assistant" | "system";
  content: string;
  sql?: string;
  loading?: boolean;
  timestamp?: string;
}

export const ChatMessage: React.FC<ChatMessageProps> = ({
  role,
  content,
  loading,
}) => {
  const isUser = role === "user";

  return (
    <div
      style={{
        display: "flex",
        gap: 12,
        padding: "16px 0",
        flexDirection: isUser ? "row-reverse" : "row",
      }}
    >
      <Avatar
        icon={isUser ? <UserOutlined /> : <RobotOutlined />}
        style={{
          backgroundColor: isUser ? "#1677ff" : "#52c41a",
          flexShrink: 0,
        }}
      />
      <div
        style={{
          maxWidth: "80%",
          background: isUser ? "#e6f4ff" : "#f5f5f5",
          borderRadius: 12,
          padding: "12px 16px",
        }}
      >
        {loading ? (
          <Text type="secondary">思考中...</Text>
        ) : (
          <Paragraph style={{ margin: 0, whiteSpace: "pre-wrap" }}>
            {content}
          </Paragraph>
        )}
      </div>
    </div>
  );
};
