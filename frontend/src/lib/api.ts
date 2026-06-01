// Thin fetch client for the pwa-api. Same-origin in production (CloudFront
// routes /api/* to API Gateway); a Vite dev proxy forwards /api in development.
// Every request carries a fresh Cognito ID token; a 401 means the session is
// gone, so we log out and bounce to /login.

import { useAuthStore } from "@/stores/auth";
import { router } from "@/router";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL as string) || "/api";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const auth = useAuthStore();
  const token = await auth.freshIdToken();

  const headers: Record<string, string> = { Accept: "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (res.status === 401) {
    auth.logout();
    void router.replace({ name: "login" });
    throw new ApiError(401, "Sesión caducada");
  }

  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json())?.error ?? detail;
    } catch {
      /* response had no JSON body */
    }
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const apiGet = <T>(path: string): Promise<T> => request<T>("GET", path);
export const apiPost = <T>(path: string, body?: unknown): Promise<T> =>
  request<T>("POST", path, body);
