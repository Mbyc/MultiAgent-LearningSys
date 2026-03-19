import {
  MutationCache,
  QueryCache,
  QueryClient,
  dehydrate,
  hydrate,
} from '@tanstack/react-query'

import { pushGlobalToast } from '@/stores/uiStore'

const QUERY_CACHE_STORAGE_KEY = 'study-record-query-cache-v2'
const LEGACY_QUERY_CACHE_STORAGE_KEYS = ['study-record-query-cache-v1']
const QUERY_CACHE_MAX_AGE_MS = 24 * 60 * 60 * 1000

function toErrorMessage(error: unknown) {
  if (error instanceof Error) {
    return error.message
  }

  return '发生了意外的请求错误。'
}

function shouldSuppressToast(meta: Record<string, unknown> | undefined) {
  return meta?.suppressToast === true
}

function shouldPersistQuery(query: {
  queryKey: readonly unknown[]
  meta?: Record<string, unknown> | undefined
}) {
  if (query.meta?.persist === false) {
    return false
  }

  if (query.meta?.persist === true) {
    return true
  }

  return false
}

export const queryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (error, query) => {
      if (shouldSuppressToast(query.meta)) {
        return
      }

      pushGlobalToast({
        tone: 'error',
        title: '请求失败',
        description: toErrorMessage(error),
      })
    },
  }),
  mutationCache: new MutationCache({
    onError: (error, _variables, _context, mutation) => {
      if (shouldSuppressToast(mutation.meta)) {
        return
      }

      pushGlobalToast({
        tone: 'error',
        title: '操作失败',
        description: toErrorMessage(error),
      })
    },
  }),
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      gcTime: 24 * 60 * 60 * 1000,
      retry: 2,
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: 0,
    },
  },
})

let persistenceInitialized = false

function restoreQueryCache() {
  if (typeof window === 'undefined') {
    return
  }

  for (const legacyKey of LEGACY_QUERY_CACHE_STORAGE_KEYS) {
    window.localStorage.removeItem(legacyKey)
  }

  const rawSnapshot = window.localStorage.getItem(QUERY_CACHE_STORAGE_KEY)
  if (!rawSnapshot) {
    return
  }

  try {
    const parsed = JSON.parse(rawSnapshot) as {
      timestamp: number
      state: ReturnType<typeof dehydrate>
    }

    if (Date.now() - parsed.timestamp > QUERY_CACHE_MAX_AGE_MS) {
      window.localStorage.removeItem(QUERY_CACHE_STORAGE_KEY)
      return
    }

    hydrate(queryClient, parsed.state)
  } catch {
    window.localStorage.removeItem(QUERY_CACHE_STORAGE_KEY)
  }
}

function persistQueryCache() {
  if (typeof window === 'undefined') {
    return
  }

  const snapshot = dehydrate(queryClient, {
    shouldDehydrateQuery: (query) =>
      query.state.status === 'success' && shouldPersistQuery(query),
  })

  if (snapshot.queries.length === 0) {
    window.localStorage.removeItem(QUERY_CACHE_STORAGE_KEY)
    return
  }

  try {
    window.localStorage.setItem(
      QUERY_CACHE_STORAGE_KEY,
      JSON.stringify({
        timestamp: Date.now(),
        state: snapshot,
      }),
    )
  } catch {
    window.localStorage.removeItem(QUERY_CACHE_STORAGE_KEY)
  }
}

export function initializeQueryClientPersistence() {
  if (typeof window === 'undefined' || persistenceInitialized) {
    return
  }

  persistenceInitialized = true
  restoreQueryCache()

  let persistTimer: number | null = null
  const schedulePersist = () => {
    if (persistTimer !== null) {
      window.clearTimeout(persistTimer)
    }

    persistTimer = window.setTimeout(() => {
      persistQueryCache()
    }, 180)
  }

  queryClient.getQueryCache().subscribe(schedulePersist)
  queryClient.getMutationCache().subscribe(schedulePersist)
}
