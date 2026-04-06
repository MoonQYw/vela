"use client";

import React from "react";
import ReactEChartsCore from "echarts-for-react";

export interface ChartConfig {
  chartType: "line" | "bar" | "pie";
  xField?: string;
  yField?: string;
  seriesField?: string;
  title?: string;
}

export interface ChartRendererProps {
  data: Record<string, unknown>[];
  config: ChartConfig;
  height?: number;
}

function buildOption(
  data: Record<string, unknown>[],
  config: ChartConfig
): Record<string, unknown> {
  const { chartType, xField, yField, title } = config;

  if (chartType === "pie" && xField && yField) {
    return {
      title: { text: title, left: "center" },
      tooltip: { trigger: "item" },
      series: [
        {
          type: "pie",
          radius: "60%",
          data: data.map((d) => ({
            name: String(d[xField] ?? ""),
            value: Number(d[yField] ?? 0),
          })),
        },
      ],
    };
  }

  return {
    title: { text: title },
    tooltip: { trigger: "axis" },
    xAxis: {
      type: "category",
      data: data.map((d) => String(d[xField ?? ""] ?? "")),
    },
    yAxis: { type: "value" },
    series: [
      {
        type: chartType === "bar" ? "bar" : "line",
        data: data.map((d) => Number(d[yField ?? ""] ?? 0)),
        smooth: chartType === "line",
      },
    ],
  };
}

export const ChartRenderer: React.FC<ChartRendererProps> = ({
  data,
  config,
  height = 350,
}) => {
  const option = buildOption(data, config);
  return <ReactEChartsCore option={option} style={{ height }} />;
};
