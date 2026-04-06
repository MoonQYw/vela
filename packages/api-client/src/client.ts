let _token: string | null = null;
let _refreshToken: string | null = null;
let _refreshPromise: Promise<void> | null = null;
let _onTokenRefreshed: ((access: string, refresh: string) => void) | null = null;

export function setAuthToken(token: string | null) {
  _token = token;
}

export function setRefreshToken(token: string | null) {
  _refreshToken = token;
}

export function onTokenRefreshed(cb: (access: string, refresh: string) => void) {
  _onTokenRefreshed = cb;
}

export function getAuthHeaders(): Record<string, string> {
  const h: Record<string, string> = { "Content-Type": "application/json" };
  if (_token) h["Authorization"] = `Bearer ${_token}`;
  return h;
}

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function tryRefreshToken(): Promise<boolean> {
  if (!_refreshToken) return false;
  if (_refreshPromise) {
    await _refreshPromise;
    return !!_token;
  }
  _refreshPromise = (async () => {
    try {
      const res = await fetch(`${BASE_URL}/api/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: _refreshToken }),
      });
      if (!res.ok) {
        _token = null;
        _refreshToken = null;
        return;
      }
      const data = await res.json();
      _token = data.access_token;
      _refreshToken = data.refresh_token;
      _onTokenRefreshed?.(data.access_token, data.refresh_token);
    } catch {
      _token = null;
      _refreshToken = null;
    } finally {
      _refreshPromise = null;
    }
  })();
  await _refreshPromise;
  return !!_token;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: { ...getAuthHeaders(), ...init?.headers },
  });

  if (res.status === 401 && !path.includes("/api/auth/")) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      res = await fetch(`${BASE_URL}${path}`, {
        ...init,
        headers: { ...getAuthHeaders(), ...init?.headers },
      });
    }
  }

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const apiClient = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: "POST", body: data ? JSON.stringify(data) : undefined }),
  put: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: "PUT", body: data ? JSON.stringify(data) : undefined }),
  patch: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: "PATCH", body: data ? JSON.stringify(data) : undefined }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};
