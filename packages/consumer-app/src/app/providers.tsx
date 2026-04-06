"use client";

import React, { useEffect } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ConfigProvider, App as AntdApp, theme } from "antd";
import zhCN from "antd/locale/zh_CN";
import { setAuthToken, setRefreshToken, onTokenRefreshed } from "@chatbi/api-client";
import { useAuthStore } from "@/store/auth";

function AuthSync({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.token);
  const refreshToken = useAuthStore((s) => s.refreshToken);
  const setTokens = useAuthStore((s) => s.setTokens);

  useEffect(() => {
    setAuthToken(token);
    setRefreshToken(refreshToken);
    onTokenRefreshed((access, refresh) => {
      setTokens(access, refresh);
    });
  }, [token, refreshToken, setTokens]);

  return <>{children}</>;
}

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = React.useState(
    () => new QueryClient({
      defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
    })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider
        locale={zhCN}
        theme={{
          algorithm: theme.defaultAlgorithm,
          token: { colorPrimary: "#1677ff", borderRadius: 8 },
        }}
      >
        <AntdApp>
          <AuthSync>{children}</AuthSync>
        </AntdApp>
      </ConfigProvider>
    </QueryClientProvider>
  );
}
