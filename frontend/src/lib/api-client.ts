import { useAuthStore } from '@/stores/authStore'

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

export async function parseError(response: Response) {
  try {
    const payload = (await response.json()) as {
      detail?: string
      message?: string
    }
    return payload.detail ?? payload.message ?? `${response.status} ${response.statusText}`
  } catch {
    return `${response.status} ${response.statusText}`.trim() || 'Request failed'
  }
}

async function rawRequest(path: string, init: RequestInit = {}) {
  return fetch(buildUrl(path), init)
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
  const headers = new Headers(options.headers)
  const { accessToken } = useAuthStore.getState()

  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }

  let response = await rawRequest(path, { ...options, headers })

  if (response.status === 401 && allowRefresh && !path.startsWith('/auth/')) {
    const nextAccessToken = await refreshAccessToken()
    if (!nextAccessToken) {
      return response
    }

    headers.set('Authorization', `Bearer ${nextAccessToken}`)
    response = await rawRequest(path, { ...options, headers })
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

  rawRequest,
}
