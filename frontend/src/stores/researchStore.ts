import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

import type {
  ResearchProgressEvent,
  ResearchStatus,
  ResearchStatusResponse,
  StartResearchResponse,
} from '@/lib/api-types'
import { ApiError, requestJsonWithAuth } from '@/lib/api-client'
import { queryClient } from '@/lib/query-client'
import {
  knowledgeMapQueryKey,
  researchReportQueryKey,
  researchReportQueryOptions,
  researchStatusQueryKey,
  researchStatusQueryOptions,
  reviewQueueQueryKey,
} from '@/lib/query-options'
import { useKnowledgeStore } from '@/stores/knowledgeStore'

export interface ResearchSession {
  sessionId: string
  threadId: string
  topic: string
  status: ResearchStatus
  progressPct: number
  currentNode: string | null
  isColdStart: boolean
  statusMessage: string | null
  completedAt: string | null
}

interface ResearchState {
  sessions: ResearchSession[]
  currentSessionId: string | null
  activeReportSessionId: string | null
  activeReport: string | null
  error: string | null
  startResearch: (topic: string) => Promise<ResearchSession>
  setCurrentSession: (sessionId: string | null) => void
  applyProgress: (payload: ResearchProgressEvent) => void
  syncSession: (sessionId: string) => Promise<void>
  fetchReport: (sessionId: string) => Promise<string | null>
  clearError: () => void
}

type PersistedResearchState = {
  sessions: ResearchSession[]
  currentSessionId: string | null
}

function mergeSession(
  sessions: ResearchSession[],
  sessionId: string,
  mutate: (session: ResearchSession) => ResearchSession,
) {
  return sessions.map((session) =>
    session.sessionId === sessionId ? mutate(session) : session,
  )
}

async function refreshKnowledgeArtifacts() {
  await Promise.allSettled([
    queryClient.invalidateQueries({ queryKey: knowledgeMapQueryKey }),
    queryClient.invalidateQueries({ queryKey: reviewQueueQueryKey }),
  ])

  const { fetchMap, fetchReviewQueue } = useKnowledgeStore.getState()
  for (let attempt = 0; attempt < 3; attempt += 1) {
    await Promise.allSettled([fetchMap(), fetchReviewQueue()])

    if (useKnowledgeStore.getState().nodes.length > 0) {
      break
    }

    await new Promise((resolve) => {
      window.setTimeout(resolve, 350 * (attempt + 1))
    })
  }
}

export const useResearchStore = create<ResearchState>()(
  persist(
    (set) => ({
      sessions: [],
      currentSessionId: null,
      activeReportSessionId: null,
      activeReport: null,
      error: null,

      startResearch: async (topic) => {
        const payload = await requestJsonWithAuth<StartResearchResponse>('/api/research/start', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ topic }),
        })

        const nextSession: ResearchSession = {
          sessionId: payload.session_id,
          threadId: payload.thread_id,
          topic,
          status: 'pending',
          progressPct: 0,
          currentNode: 'queued',
          isColdStart: payload.is_cold_start,
          statusMessage: payload.message,
          completedAt: null,
        }

        queryClient.setQueryData(researchStatusQueryKey(nextSession.sessionId), {
          session_id: nextSession.sessionId,
          thread_id: nextSession.threadId,
          status: nextSession.status,
          progress_pct: nextSession.progressPct,
          current_node: nextSession.currentNode,
        } satisfies ResearchStatusResponse)

        set((state) => ({
          sessions: [
            nextSession,
            ...state.sessions.filter((item) => item.sessionId !== nextSession.sessionId),
          ],
          currentSessionId: nextSession.sessionId,
          error: null,
        }))

        return nextSession
      },

      setCurrentSession: (sessionId) =>
        set((state) => ({
          currentSessionId: sessionId,
          activeReport: state.activeReportSessionId === sessionId ? state.activeReport : null,
          activeReportSessionId:
            state.activeReportSessionId === sessionId ? state.activeReportSessionId : null,
        })),

      applyProgress: (payload) => {
        const sessionId = payload.session_id
        if (!sessionId) {
          return
        }

        set((state) => ({
          sessions: mergeSession(state.sessions, sessionId, (session) => ({
            ...session,
            threadId: payload.thread_id ?? session.threadId,
            status: payload.status ?? session.status,
            progressPct: payload.progress_pct ?? session.progressPct,
            currentNode: payload.current_node ?? session.currentNode,
            statusMessage: payload.message ?? session.statusMessage,
          })),
        }))

        queryClient.setQueryData(researchStatusQueryKey(sessionId), {
          session_id: sessionId,
          thread_id: payload.thread_id ?? null,
          status: payload.status ?? 'running',
          progress_pct: payload.progress_pct ?? 0,
          current_node: payload.current_node ?? null,
        } satisfies ResearchStatusResponse)

        if (payload.status === 'completed') {
          void refreshKnowledgeArtifacts()
        }
      },

      syncSession: async (sessionId) => {
        try {
          const payload = await queryClient.fetchQuery(researchStatusQueryOptions(sessionId))

          set((state) => ({
            sessions: mergeSession(state.sessions, sessionId, (session) => ({
              ...session,
              threadId: payload.thread_id ?? session.threadId,
              status: payload.status,
              progressPct: payload.progress_pct,
              currentNode: payload.current_node,
            })),
            error: null,
          }))

          if (payload.status === 'completed') {
            await refreshKnowledgeArtifacts()
          }
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : '同步研究会话失败。',
          })
        }
      },

      fetchReport: async (sessionId) => {
        try {
          const payload = await queryClient.fetchQuery(researchReportQueryOptions(sessionId))

          set((state) => ({
            sessions: mergeSession(state.sessions, sessionId, (session) => ({
              ...session,
              topic: payload.topic,
              status: 'completed',
              progressPct: 100,
              currentNode: 'notify_complete',
              completedAt: payload.completed_at,
            })),
            activeReportSessionId: sessionId,
            activeReport: payload.final_report,
            error: null,
          }))

          queryClient.setQueryData(researchReportQueryKey(sessionId), payload)
          await refreshKnowledgeArtifacts()
          return payload.final_report
        } catch (error) {
          if (error instanceof ApiError && error.status === 404) {
            return null
          }

          set({
            error: error instanceof Error ? error.message : '加载研究报告失败。',
          })
          return null
        }
      },

      clearError: () => set({ error: null }),
    }),
    {
      name: 'research-store-v3',
      version: 3,
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        sessions: state.sessions,
        currentSessionId: state.currentSessionId,
      }),
      migrate: (persistedState) => {
        const snapshot = (persistedState ?? {}) as Partial<PersistedResearchState>
        return {
          sessions: snapshot.sessions ?? [],
          currentSessionId: snapshot.currentSessionId ?? null,
          activeReportSessionId: null,
          activeReport: null,
        }
      },
    },
  ),
)
