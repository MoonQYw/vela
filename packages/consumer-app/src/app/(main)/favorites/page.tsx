"use client";

import React from "react";
import { Typography, Empty } from "antd";

export default function FavoritesPage() {
  return (
    <div style={{ padding: 24, maxWidth: 800, margin: "0 auto" }}>
      <Typography.Title level={4}>收藏</Typography.Title>
      <Empty description="暂无收藏内容（V1.0 版本上线）" />
    </div>
  );
}
