import { describe, it, expect, vi, beforeEach } from "vitest";
import { sseClient, type SseCallbacks } from "../sse";

function createMockReadableStream(chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  let idx = 0;
  return new ReadableStream({
    pull(controller) {
      if (idx < chunks.length) {
        controller.enqueue(encoder.encode(chunks[idx]));
        idx++;
      } else {
        controller.close();
      }
    },
  });
}

describe("sseClient", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("returns an AbortController", () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      body: createMockReadableStream([]),
    });

    const ctrl = sseClient("/api/chat", {}, {
      onMessage: () => {},
    });

    expect(ctrl).toBeInstanceOf(AbortController);
  });

  it("parses SSE events correctly", async () => {
    const events: Array<{ event: string; data: string }> = [];

    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      body: createMockReadableStream([
        "event:step\ndata:{\"step\":\"intent\"}\n\n",
        "event:sql\ndata:{\"data\":\"SELECT 1\"}\n\n",
      ]),
    });

    const done = new Promise<void>((resolve) => {
      sseClient("/api/chat", { message: "test" }, {
        onMessage: (event, data) => {
          events.push({ event, data });
        },
        onDone: resolve,
      });
    });

    await done;

    expect(events.length).toBe(2);
    expect(events[0].event).toBe("step");
    expect(JSON.parse(events[0].data)).toEqual({ step: "intent" });
    expect(events[1].event).toBe("sql");
  });

  it("calls onError for HTTP error", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      body: null,
    });

    const error = new Promise<Error>((resolve) => {
      sseClient("/api/chat", {}, {
        onMessage: () => {},
        onError: resolve,
      });
    });

    const err = await error;
    expect(err.message).toContain("500");
  });

  it("calls onDone when stream completes", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      body: createMockReadableStream(["data:hello\n\n"]),
    });

    const done = new Promise<void>((resolve) => {
      sseClient("/api/chat", {}, {
        onMessage: () => {},
        onDone: resolve,
      });
    });

    await done;
  });

  it("does not call onError for AbortError", async () => {
    const onError = vi.fn();

    globalThis.fetch = vi.fn().mockImplementation(() => {
      return Promise.reject(Object.assign(new Error("aborted"), { name: "AbortError" }));
    });

    sseClient("/api/chat", {}, {
      onMessage: () => {},
      onError,
    });

    await new Promise((r) => setTimeout(r, 50));
    expect(onError).not.toHaveBeenCalled();
  });

  it("sends POST with JSON body", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      body: createMockReadableStream([]),
    });

    sseClient("/api/chat", { message: "hello", conversation_id: "c1" }, {
      onMessage: () => {},
    });

    await new Promise((r) => setTimeout(r, 10));

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/chat"),
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ message: "hello", conversation_id: "c1" }),
      })
    );
  });
});
