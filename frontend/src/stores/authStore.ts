import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''

export interface User {
  id: string
  email: string
}

export interface TokenBundle {
  access_token: string
  refresh_token: string
  token_type: string
  user: User
}

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  setSession: (bundle: TokenBundle) => void
  clearSession: () => void
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string) => Promise<void>
  refresh: () => Promise<string | null>
  logout: () => Promise<void>
  isAuthenticated: () => boolean
}

function buildUrl(path: string) {
  return `${API_BASE_URL}${path}`
}

async function parseAuthError(response: Response) {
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

async function authRequest(path: string, body: unknown) {
  const response = await fetch(buildUrl(path), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    throw new Error(await parseAuthError(response))
  }

  return (await response.json()) as TokenBundle
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,

      setSession: (bundle) =>
        set({
          user: bundle.user,
          accessToken: bundle.access_token,
          refreshToken: bundle.refresh_token,
        }),

      clearSession: () =>
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
        }),

      login: async (email, password) => {
        const bundle = await authRequest('/auth/login', { email, password })
        get().setSession(bundle)
      },

      register: async (email, password) => {
        const bundle = await authRequest('/auth/register', { email, password })
        get().setSession(bundle)
      },

      refresh: async () => {
        const refreshToken = get().refreshToken
        if (!refreshToken) {
          get().clearSession()
          return null
        }

        try {
          const bundle = await authRequest('/auth/refresh', {
            refresh_token: refreshToken,
          })
          get().setSession(bundle)
          return bundle.access_token
        } catch {
          get().clearSession()
          return null
        }
      },

      logout: async () => {
        const refreshToken = get().refreshToken

        if (refreshToken) {
          await fetch(buildUrl('/auth/logout'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refreshToken }),
          }).catch(() => undefined)
        }

        get().clearSession()
      },

      isAuthenticated: () => Boolean(get().accessToken && get().refreshToken),
    }),
    {
      name: 'auth-store',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
      }),
    },
  ),
)
