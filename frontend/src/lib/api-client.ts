import { useAuthStore } from '@/stores/authStore'
import { buildLlmHeaders, useSettingsStore } from '@/stores/settingsStore'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function buildUrl(path: string) {
  return `${API_BASE_URL}${path}`
}

function withRuntimeHeaders(input?: HeadersInit) {
  const headers = new Headers(buildLlmHeaders(useSettingsStore.getState()))
  const customHeaders = new Headers(input)
  customHeaders.forEach((value, key) => {
    headers.set(key, value)
  })
  return headers
}

export async function parseError(response: Response) {
  try {
    const payload = (await response.json()) as {
      detail?: string
      message?: string
    }
    return payload.detail ?? payload.message ?? `${response.status} ${response.statusText}`
  } catch {
    return `${response.status} ${response.statusText}`.trim() || '请求失败'
  }
}

async function rawRequest(path: string, init: RequestInit = {}) {
  return fetch(buildUrl(path), { ...init, headers: withRuntimeHeaders(init.headers) })
}

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = useAuthStore.getState().refresh().finally(() => {
      refreshPromise = null
    })
  }

  return refreshPromise
}

export async function fetchWithAuth(
  path: string,
  options: RequestInit = {},
  allowRefresh = true,
): Promise<Response> {
  const headers = withRuntimeHeaders(options.headers)
  const { accessToken } = useAuthStore.getState()

  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }

  let response = await fetch(buildUrl(path), { ...options, headers })

  if (response.status === 401 && allowRefresh && !path.startsWith('/auth/')) {
    const nextAccessToken = await refreshAccessToken()
    if (!nextAccessToken) {
      return response
    }

    headers.set('Authorization', `Bearer ${nextAccessToken}`)
    response = await fetch(buildUrl(path), { ...options, headers })
  }

  return response
}

export async function requestJson<T>(path: string, init: RequestInit = {}) {
  const response = await rawRequest(path, init)
  if (!response.ok) {
    throw new ApiError(response.status, await parseError(response))
  }
  return (await response.json()) as T
}

export async function requestJsonWithAuth<T>(path: string, init: RequestInit = {}) {
  const response = await fetchWithAuth(path, init)
  if (!response.ok) {
    if (response.status === 401) {
      useAuthStore.getState().clearSession()
    }
    throw new ApiError(response.status, await parseError(response))
  }
  return (await response.json()) as T
}

export const api = {
  get: (path: string) => fetchWithAuth(path, { method: 'GET' }),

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

  delete: (path: string) => fetchWithAuth(path, { method: 'DELETE' }),

  rawRequest,
}
