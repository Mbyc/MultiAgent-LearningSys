/**
 * 基础 API 客户端
 *
 * 提供带 JWT 自动注入和 401 自动刷新的 fetch 封装。
 * 完整实现见 Phase 4 (T4.1)。
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''

/** 从 authStore 懒加载 accessToken，避免循环依赖 */
function getAccessToken(): string | null {
  // 直接从 localStorage 读取，避免 Zustand 循环依赖
  try {
    const raw = localStorage.getItem('auth-store')
    if (!raw) return null
    const parsed = JSON.parse(raw) as { state?: { accessToken?: string } }
    return parsed.state?.accessToken ?? null
  } catch {
    return null
  }
}

async function refreshAccessToken(): Promise<string | null> {
  // TODO: Phase 4 (T4.1) — 实现 Refresh Token 流程
  return null
}

/** 带 JWT 注入的 fetch，401 时自动尝试刷新 */
export async function fetchWithAuth(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const token = getAccessToken()
  const headers = new Headers(options.headers)

  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  let response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers })

  // 401：尝试刷新 token 后重试一次
  if (response.status === 401) {
    const newToken = await refreshAccessToken()
    if (newToken) {
      headers.set('Authorization', `Bearer ${newToken}`)
      response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers })
    }
  }

  return response
}

/** 便捷方法封装 */
export const api = {
  get: (path: string) =>
    fetchWithAuth(path, { method: 'GET' }),

  post: <T>(path: string, data: T) =>
    fetchWithAuth(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),

  put: <T>(path: string, data: T) =>
    fetchWithAuth(path, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),

  delete: (path: string) =>
    fetchWithAuth(path, { method: 'DELETE' }),
}
