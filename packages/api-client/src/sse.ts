import { getAuthHeaders } from "./client";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface SseCallbacks {
  onMessage: (event: string, data: string) => void;
  onError?: (err: Error) => void;
  onDone?: () => void;
}

export function sseClient(
  path: string,
  body: unknown,
  callbacks: SseCallbacks
): AbortController {
  const ctrl = new AbortController();

  const headers = getAuthHeaders();

  fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
    signal: ctrl.signal,
  })
    .then(async (res) => {
      if (!res.ok || !res.body) {
        callbacks.onError?.(new Error(`HTTP ${res.status}`));
        return;
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });

        const lines = buf.split("\n");
        buf = lines.pop() ?? "";

        let currentEvent = "message";
        for (const line of lines) {
          if (line.startsWith("event:")) {
            currentEvent = line.slice(6).trim();
          } else if (line.startsWith("data:")) {
            callbacks.onMessage(currentEvent, line.slice(5).trim());
          }
        }
      }
      callbacks.onDone?.();
    })
    .catch((err) => {
      if (err.name !== "AbortError") callbacks.onError?.(err);
    });

  return ctrl;
}
