import { create } from "zustand";
import type { CanonicalText, QueryResult, ChartConfig } from "@chatbi/api-client";

interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  canonicalText?: CanonicalText | null;
  sql?: string | null;
  queryResult?: QueryResult | null;
  chartConfig?: ChartConfig | null;
  feedback?: "good" | "bad" | null;
  loading?: boolean;
}

interface ChatState {
  conversationId: string | null;
  messages: ChatMessage[];
  isStreaming: boolean;
  setConversationId: (id: string | null) => void;
  addMessage: (msg: ChatMessage) => void;
  updateLastAssistant: (update: Partial<ChatMessage>) => void;
  setStreaming: (v: boolean) => void;
  clearMessages: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
  conversationId: null,
  messages: [],
  isStreaming: false,
  setConversationId: (id) => set({ conversationId: id }),
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  updateLastAssistant: (update) =>
    set((s) => {
      const msgs = [...s.messages];
      for (let i = msgs.length - 1; i >= 0; i--) {
        if (msgs[i].role === "assistant") {
          msgs[i] = { ...msgs[i], ...update };
          break;
        }
      }
      return { messages: msgs };
    }),
  setStreaming: (v) => set({ isStreaming: v }),
  clearMessages: () => set({ messages: [], conversationId: null }),
}));
