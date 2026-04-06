"use client";

import React from "react";
import { Layout } from "antd";

const { Header, Sider, Content } = Layout;

export interface AppLayoutProps {
  sidebar?: React.ReactNode;
  header?: React.ReactNode;
  children: React.ReactNode;
  siderWidth?: number;
}

export const AppLayout: React.FC<AppLayoutProps> = ({
  sidebar,
  header,
  children,
  siderWidth = 260,
}) => {
  return (
    <Layout style={{ minHeight: "100vh" }}>
      {sidebar && (
        <Sider width={siderWidth} theme="light" style={{ borderRight: "1px solid #f0f0f0" }}>
          {sidebar}
        </Sider>
      )}
      <Layout>
        {header && (
          <Header
            style={{
              background: "#fff",
              padding: "0 24px",
              borderBottom: "1px solid #f0f0f0",
              display: "flex",
              alignItems: "center",
              height: 56,
            }}
          >
            {header}
          </Header>
        )}
        <Content style={{ padding: 24, overflow: "auto" }}>{children}</Content>
      </Layout>
    </Layout>
  );
};
