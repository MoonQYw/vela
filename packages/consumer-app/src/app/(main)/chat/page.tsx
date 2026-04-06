"use client";

import React, { useRef, useEffect, useCallback, useState } from "react";
import { Input, Button, Space, Collapse, Tag, Tooltip, message as antMessage } from "antd";
import {
  SendOutlined,
  LikeOutlined,
  DislikeOutlined,
  LikeFilled,
  DislikeFilled,
  EditOutlined,
  ReloadOutlined,
} from "@ant-design/icons";
import { ChatMessage, SQLViewer, DataTable, CanonicalTextEditor, ChartRenderer } from "@chatbi/ui";
import { apiClient, sseClient } from "@chatbi/api-client";
import { useChatStore } from "@/store/chat";
import { useAuthStore } from "@/store/auth";

export default function ChatPage() {
  const [input, setInput] = React.useState("");
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const {
    messages, conversationId, isStreaming,
    addMessage, updateLastAssistant, setConversationId, setStreaming,
  } = useChatStore();
  const token = useAuthStore((s) => s.token);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    apiClient.get<{ suggestions: string[] }>("/api/consumer/suggestions")
      .then((res) => setSuggestions(res.suggestions || []))
      .catch(() => {});
  }, []);

  const handleSend = useCallback((text?: string) => {
    const msg = (text || input).trim();
    if (!msg || isStreaming) return;
    setInput("");

    addMessage({ id: Date.now().toString(), role: "user", content: msg });
    addMessage({ id: (Date.now() + 1).toString(), role: "assistant", content: "", loading: true });
    setStreaming(true);

    abortRef.current?.abort();
    abortRef.current = sseClient(
      "/api/consumer/chat",
      { message: msg, conversation_id: conversationId },
      {
        onMessage: (event, data) => {
          try {
            const parsed = JSON.parse(data);
            switch (event) {
              case "canonical_text":
                updateLastAssistant({ canonicalText: parsed.data, loading: false });
                break;
              case "sql":
                updateLastAssistant({ sql: parsed.data });
                break;
              case "query_result":
                updateLastAssistant({ queryResult: parsed.data });
                break;
              case "chart_config":
                updateLastAssistant({ chartConfig: parsed.data });
                break;
              case "summary":
                updateLastAssistant({ content: parsed.data, loading: false });
                break;
              case "conversation":
                setConversationId(parsed.conversation_id);
                break;
              case "clarification":
                updateLastAssistant({
                  content: parsed.message || "需要更多信息",
                  loading: false,
                });
                break;
              case "step":
                if (parsed.step === "sql_repair") {
                  updateLastAssistant({ content: `正在修复 SQL（第 ${parsed.data?.attempt || 0} 次）...` });
                }
                break;
              case "error":
                updateLastAssistant({ content: parsed.message || "出错了", loading: false });
                break;
            }
          } catch {}
        },
        onDone: () => setStreaming(false),
        onError: () => {
          updateLastAssistant({ content: "请求失败，请重试", loading: false });
          setStreaming(false);
        },
      }
    );
  }, [input, isStreaming, conversationId, addMessage, updateLastAssistant, setConversationId, setStreaming]);

  const handleFeedback = useCallback(async (msgId: string, feedback: "good" | "bad") => {
    if (!conversationId) return;
    try {
      await apiClient.post(`/api/consumer/chat/${conversationId}/feedback`, {
        feedback,
        comment: "",
      });
      updateLastAssistant({ feedback });
      antMessage.success(feedback === "good" ? "感谢正面反馈！" : "感谢反馈，我们会改进");
    } catch {
      antMessage.error("反馈提交失败");
    }
  }, [conversationId, updateLastAssistant]);

  const handleCanonicalEdit = useCallback((canonicalText: any) => {
    if (!conversationId || isStreaming) return;
    const msg = "基于修正后的意图重新查询";
    addMessage({ id: Date.now().toString(), role: "user", content: msg });
    addMessage({ id: (Date.now() + 1).toString(), role: "assistant", content: "", loading: true });
    setStreaming(true);

    abortRef.current?.abort();
    abortRef.current = sseClient(
      "/api/consumer/chat",
      { message: msg, conversation_id: conversationId, canonical_text: canonicalText },
      {
        onMessage: (event, data) => {
          try {
            const parsed = JSON.parse(data);
            switch (event) {
              case "canonical_text":
                updateLastAssistant({ canonicalText: parsed.data, loading: false });
                break;
              case "sql":
                updateLastAssistant({ sql: parsed.data });
                break;
              case "query_result":
                updateLastAssistant({ queryResult: parsed.data });
                break;
              case "chart_config":
                updateLastAssistant({ chartConfig: parsed.data });
                break;
              case "summary":
                updateLastAssistant({ content: parsed.data, loading: false });
                break;
              case "error":
                updateLastAssistant({ content: parsed.message || "出错了", loading: false });
                break;
            }
          } catch {}
        },
        onDone: () => setStreaming(false),
        onError: () => {
          updateLastAssistant({ content: "请求失败，请重试", loading: false });
          setStreaming(false);
        },
      }
    );
  }, [conversationId, isStreaming, addMessage, updateLastAssistant, setStreaming]);

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh" }}>
      {/* Message list */}
      <div style={{ flex: 1, overflow: "auto", padding: "16px 24px" }}>
        {messages.length === 0 && (
          <div style={{ textAlign: "center", marginTop: 80, color: "#999" }}>
            <h2>欢迎使用 ChatBI</h2>
            <p style={{ marginBottom: 24 }}>输入你的数据问题，或点击下方推荐问题开始</p>
            {suggestions.length > 0 && (
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 8 }}>
                {suggestions.map((s, i) => (
                  <Tag
                    key={i}
                    color="blue"
                    style={{ cursor: "pointer", padding: "4px 12px", fontSize: 14 }}
                    onClick={() => handleSend(s)}
                  >
                    {s}
                  </Tag>
                ))}
              </div>
            )}
          </div>
        )}
        {messages.map((msg, idx) => (
          <div key={msg.id}>
            <ChatMessage role={msg.role} content={msg.content} loading={msg.loading} />

            {msg.role === "assistant" && msg.canonicalText && (
              <div style={{ marginLeft: 48, marginBottom: 12 }}>
                <CanonicalTextEditor
                  value={msg.canonicalText}
                  readonly={false}
                  onConfirm={() => handleCanonicalEdit(msg.canonicalText)}
                  onEdit={() => handleCanonicalEdit(msg.canonicalText)}
                />
              </div>
            )}

            {msg.sql && (
              <div style={{ marginLeft: 48, marginBottom: 12 }}>
                <Collapse
                  size="small"
                  items={[{ key: "sql", label: "查看 SQL", children: <SQLViewer sql={msg.sql} /> }]}
                />
              </div>
            )}

            {msg.queryResult && msg.queryResult.columns && msg.queryResult.columns.length > 0 && (
              <div style={{ marginLeft: 48, marginBottom: 12 }}>
                <DataTable columns={msg.queryResult.columns} rows={msg.queryResult.rows} />
              </div>
            )}

            {msg.chartConfig && msg.queryResult && msg.queryResult.rows && msg.queryResult.rows.length > 0 && (
              <div style={{ marginLeft: 48, marginBottom: 12 }}>
                <ChartRenderer
                  data={msg.queryResult.rows}
                  config={msg.chartConfig}
                  height={300}
                />
              </div>
            )}

            {msg.role === "assistant" && !msg.loading && msg.content && (
              <div style={{ marginLeft: 48, marginBottom: 16 }}>
                <Space size="small">
                  <Tooltip title="有帮助">
                    <Button
                      type="text"
                      size="small"
                      icon={(msg as any).feedback === "good" ? <LikeFilled style={{ color: "#52c41a" }} /> : <LikeOutlined />}
                      onClick={() => handleFeedback(msg.id, "good")}
                    />
                  </Tooltip>
                  <Tooltip title="需要改进">
                    <Button
                      type="text"
                      size="small"
                      icon={(msg as any).feedback === "bad" ? <DislikeFilled style={{ color: "#ff4d4f" }} /> : <DislikeOutlined />}
                      onClick={() => handleFeedback(msg.id, "bad")}
                    />
                  </Tooltip>
                </Space>
              </div>
            )}
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input area */}
      <div style={{ padding: "12px 24px", borderTop: "1px solid #f0f0f0", background: "#fff" }}>
        <Space.Compact style={{ width: "100%" }}>
          <Input
            size="large"
            placeholder="输入你的数据问题..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onPressEnter={() => handleSend()}
            disabled={isStreaming}
          />
          <Button
            type="primary"
            size="large"
            icon={<SendOutlined />}
            onClick={() => handleSend()}
            loading={isStreaming}
          />
        </Space.Compact>
      </div>
    </div>
  );
}
