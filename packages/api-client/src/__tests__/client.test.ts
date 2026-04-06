import { describe, it, expect, beforeEach, vi } from "vitest";
import { setAuthToken, getAuthHeaders, apiClient } from "../client";

describe("setAuthToken / getAuthHeaders", () => {
  beforeEach(() => {
    setAuthToken(null);
  });

  it("returns Content-Type header when no token set", () => {
    const headers = getAuthHeaders();
    expect(headers["Content-Type"]).toBe("application/json");
    expect(headers["Authorization"]).toBeUndefined();
  });

  it("includes Authorization header after setting token", () => {
    setAuthToken("my-jwt-token");
    const headers = getAuthHeaders();
    expect(headers["Authorization"]).toBe("Bearer my-jwt-token");
  });

  it("removes Authorization header after clearing token", () => {
    setAuthToken("token");
    setAuthToken(null);
    const headers = getAuthHeaders();
    expect(headers["Authorization"]).toBeUndefined();
  });
});

describe("apiClient", () => {
  beforeEach(() => {
    setAuthToken(null);
    vi.restoreAllMocks();
  });

  it("GET request calls fetch with correct params", async () => {
    const mockResponse = { data: "test" };
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve(mockResponse),
    });

    const result = await apiClient.get<typeof mockResponse>("/api/test");
    expect(result).toEqual(mockResponse);
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/test"),
      expect.objectContaining({
        headers: expect.objectContaining({ "Content-Type": "application/json" }),
      })
    );
  });

  it("POST request includes JSON body", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ id: "1" }),
    });

    await apiClient.post("/api/items", { name: "test" });
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/items"),
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ name: "test" }),
      })
    );
  });

  it("PUT request includes JSON body", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({}),
    });

    await apiClient.put("/api/items/1", { name: "updated" });
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/items/1"),
      expect.objectContaining({
        method: "PUT",
        body: JSON.stringify({ name: "updated" }),
      })
    );
  });

  it("DELETE request uses correct method", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({}),
    });

    await apiClient.delete("/api/items/1");
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/items/1"),
      expect.objectContaining({ method: "DELETE" })
    );
  });

  it("throws on non-OK response with detail message", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      json: () => Promise.resolve({ detail: "Not found" }),
    });

    await expect(apiClient.get("/api/missing")).rejects.toThrow("Not found");
  });

  it("throws with HTTP status when no detail in error body", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      json: () => Promise.resolve({}),
    });

    await expect(apiClient.get("/api/error")).rejects.toThrow("HTTP 500");
  });

  it("throws with HTTP status when error body is unparseable", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 502,
      json: () => Promise.reject(new Error("not json")),
    });

    await expect(apiClient.get("/api/gateway-error")).rejects.toThrow("HTTP 502");
  });

  it("sends auth token when set", async () => {
    setAuthToken("abc123");
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({}),
    });

    await apiClient.get("/api/protected");
    expect(fetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: "Bearer abc123",
        }),
      })
    );
  });
});
