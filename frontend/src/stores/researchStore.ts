import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

import { ApiError, requestJsonWithAuth } from '@/lib/api-client'

type ResearchStatus = 'pending' | 'running' | 'completed' | 'failed'

interface StartResearchResponse {
  session_id: string
  thread_id: string
  is_cold_start: boolean
  message: string
}

interface ResearchStatusResponse {
  session_id: string
  status: ResearchStatus
  progress_pct: number
  current_node: string | null
  thread_id: string | null
}

interface ResearchReportResponse {
  session_id: string
  topic: string
  final_report: string
  completed_at: string | null
}

export interface ResearchSession {
  sessionId: string
  threadId: string
  topic: string
  status: ResearchStatus
  progressPct: number
  currentNode: string | null
  report: string | null
  isColdStart: boolean
  statusMessage: string | null
  completedAt: string | null
}

interface ResearchProgressEvent {
  session_id?: string
  thread_id?: string | null
  status?: ResearchStatus
  progress_pct?: number
  current_node?: string | null
  message?: string
}

interface ResearchState {
  sessions: ResearchSession[]
  currentSessionId: string | null
  error: string | null
  startResearch: (topic: string) => Promise<ResearchSession>
  setCurrentSession: (sessionId: string | null) => void
  applyProgress: (payload: ResearchProgressEvent) => void
  syncSession: (sessionId: string) => Promise<void>
  fetchReport: (sessionId: string) => Promise<string | null>
  clearError: () => void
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

export const useResearchStore = create<ResearchState>()(
  persist(
    (set, get) => ({
      sessions: [],
      currentSessionId: null,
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
          report: null,
          isColdStart: payload.is_cold_start,
          statusMessage: payload.message,
          completedAt: null,
        }

        set((state) => ({
          sessions: [nextSession, ...state.sessions.filter((item) => item.sessionId !== nextSession.sessionId)],
          currentSessionId: nextSession.sessionId,
          error: null,
        }))

        return nextSession
      },

      setCurrentSession: (sessionId) => set({ currentSessionId: sessionId }),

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
      },

      syncSession: async (sessionId) => {
        try {
          const payload = await requestJsonWithAuth<ResearchStatusResponse>(
            `/api/research/${sessionId}/status`,
          )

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
            await get().fetchReport(sessionId)
          }
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to sync research session.',
          })
        }
      },

      fetchReport: async (sessionId) => {
        try {
          const payload = await requestJsonWithAuth<ResearchReportResponse>(
            `/api/research/${sessionId}/report`,
          )

          set((state) => ({
            sessions: mergeSession(state.sessions, sessionId, (session) => ({
              ...session,
              topic: payload.topic,
              report: payload.final_report,
              status: 'completed',
              progressPct: 100,
              currentNode: 'notify_complete',
              completedAt: payload.completed_at,
            })),
            error: null,
          }))

          return payload.final_report
        } catch (error) {
          if (error instanceof ApiError && error.status === 404) {
            return null
          }
          set({
            error: error instanceof Error ? error.message : 'Failed to load research report.',
          })
          return null
        }
      },

      clearError: () => set({ error: null }),
    }),
    {
      name: 'research-store',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        sessions: state.sessions,
        currentSessionId: state.currentSessionId,
      }),
    },
  ),
)
