"use client";

import React, { useEffect } from "react";
import { Layout, Menu, Typography, theme, Spin, Button } from "antd";
import {
  DatabaseOutlined,
  TableOutlined,
  AppstoreOutlined,
  RobotOutlined,
  FileTextOutlined,
  CodeOutlined,
  ExperimentOutlined,
  UserOutlined,
  SafetyOutlined,
  AuditOutlined,
  LogoutOutlined,
} from "@ant-design/icons";
import { useRouter, usePathname } from "next/navigation";
import { useAuthStore } from "@/store/auth";

const { Sider, Content } = Layout;
const { Text } = Typography;

const menuItems = [
  { key: "/datasources", icon: <DatabaseOutlined />, label: "数据源" },
  { key: "/metadata", icon: <TableOutlined />, label: "元数据" },
  { key: "/semantic-layer", icon: <AppstoreOutlined />, label: "语义层" },
  { key: "/agents", icon: <RobotOutlined />, label: "Agent 编排" },
  { key: "/prompts", icon: <FileTextOutlined />, label: "Prompt 管理" },
  { key: "/sql-examples", icon: <CodeOutlined />, label: "SQL 样例" },
  { key: "/evaluation", icon: <ExperimentOutlined />, label: "评测" },
  { type: "divider" as const },
  { key: "/users", icon: <UserOutlined />, label: "用户管理" },
  { key: "/roles", icon: <SafetyOutlined />, label: "角色权限" },
  { key: "/policies", icon: <AuditOutlined />, label: "数据策略" },
];

export default function BuilderLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const authToken = useAuthStore((s) => s.token);
  const hasHydrated = useAuthStore((s) => s._hasHydrated);
  const logout = useAuthStore((s) => s.logout);
  const { token } = theme.useToken();

  useEffect(() => {
    if (hasHydrated && !authToken) {
      router.replace("/login");
    }
  }, [authToken, hasHydrated, router]);

  if (!hasHydrated || !authToken) {
    return (
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", minHeight: "100vh" }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider width={220} theme="light" style={{ borderRight: `1px solid ${token.colorBorderSecondary}` }}>
        <div style={{ padding: "16px 20px", borderBottom: `1px solid ${token.colorBorderSecondary}` }}>
          <Text strong style={{ fontSize: 16 }}>Vela Builder</Text>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[pathname]}
          items={menuItems}
          onClick={({ key }) => router.push(key)}
          style={{ border: "none", marginTop: 4 }}
        />
        <div style={{ position: "absolute", bottom: 16, left: 16 }}>
          <Button type="text" icon={<LogoutOutlined />} onClick={() => { logout(); router.push("/login"); }}>
            退出
          </Button>
        </div>
      </Sider>
      <Content style={{ padding: 24, overflow: "auto" }}>{children}</Content>
    </Layout>
  );
}
