"use client";

import React, { useEffect } from "react";
import { Layout, Menu, Typography, Button, theme, Spin } from "antd";
import {
  MessageOutlined,
  HistoryOutlined,
  StarOutlined,
  LogoutOutlined,
  PlusOutlined,
} from "@ant-design/icons";
import { useRouter, usePathname } from "next/navigation";
import { useAuthStore } from "@/store/auth";
import { useChatStore } from "@/store/chat";

const { Sider, Content, Header } = Layout;
const { Text } = Typography;

export default function MainLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const token = useAuthStore((s) => s.token);
  const hasHydrated = useAuthStore((s) => s._hasHydrated);
  const logout = useAuthStore((s) => s.logout);
  const clearMessages = useChatStore((s) => s.clearMessages);
  const { token: themeToken } = theme.useToken();

  useEffect(() => {
    if (hasHydrated && !token) {
      router.replace("/login");
    }
  }, [token, hasHydrated, router]);

  if (!hasHydrated || !token) {
    return (
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", minHeight: "100vh" }}>
        <Spin size="large" />
      </div>
    );
  }

  const menuItems = [
    { key: "/chat", icon: <MessageOutlined />, label: "对话" },
    { key: "/history", icon: <HistoryOutlined />, label: "历史" },
    { key: "/favorites", icon: <StarOutlined />, label: "收藏" },
  ];

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider width={240} theme="light" style={{ borderRight: `1px solid ${themeToken.colorBorderSecondary}` }}>
        <div style={{ padding: "16px", borderBottom: `1px solid ${themeToken.colorBorderSecondary}` }}>
          <Text strong style={{ fontSize: 18 }}>Vela</Text>
        </div>
        <div style={{ padding: "12px 16px" }}>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            block
            onClick={() => { clearMessages(); router.push("/chat"); }}
          >
            新对话
          </Button>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[pathname]}
          items={menuItems}
          onClick={({ key }) => router.push(key)}
          style={{ border: "none" }}
        />
        <div style={{ position: "absolute", bottom: 16, left: 16 }}>
          <Button type="text" icon={<LogoutOutlined />} onClick={() => { logout(); router.push("/login"); }}>
            退出
          </Button>
        </div>
      </Sider>
      <Content style={{ padding: 0, overflow: "auto" }}>{children}</Content>
    </Layout>
  );
}
