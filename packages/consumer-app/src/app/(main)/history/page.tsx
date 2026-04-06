"use client";

import React from "react";
import { List, Typography, Card, Empty } from "antd";
import { MessageOutlined } from "@ant-design/icons";
import { useRouter } from "next/navigation";
import { useConversations } from "@chatbi/api-client";
import { useChatStore } from "@/store/chat";

const { Text } = Typography;

export default function HistoryPage() {
  const router = useRouter();
  const { data, isLoading } = useConversations();
  const setConversationId = useChatStore((s) => s.setConversationId);

  const items = data?.items ?? [];

  return (
    <div style={{ padding: 24, maxWidth: 800, margin: "0 auto" }}>
      <Typography.Title level={4}>对话历史</Typography.Title>
      {items.length === 0 && !isLoading ? (
        <Empty description="暂无历史对话" />
      ) : (
        <List
          loading={isLoading}
          dataSource={items}
          renderItem={(item: any) => (
            <List.Item
              style={{ cursor: "pointer" }}
              onClick={() => {
                setConversationId(item.id);
                router.push("/chat");
              }}
            >
              <List.Item.Meta
                avatar={<MessageOutlined style={{ fontSize: 20, color: "#1677ff" }} />}
                title={item.title || "未命名对话"}
                description={
                  <Text type="secondary">
                    {new Date(item.created_at).toLocaleString("zh-CN")}
                  </Text>
                }
              />
            </List.Item>
          )}
        />
      )}
    </div>
  );
}
