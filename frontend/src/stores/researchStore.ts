/**
 * 深度研究会话状态管理（Zustand）
 *
 * 完整实现见 Phase 5 (T5.1)
 */

import { create } from 'zustand'
import { api } from '@/lib/api-client'

export interface ResearchSession {
  sessionId: string
  threadId: string
  topic: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progressPct: number
  report: string | null
  isColdStart: boolean
}

interface ResearchState {
  sessions: ResearchSession[]
  currentSessionId: string | null
  startResearch: (topic: string) => Promise<ResearchSession>
  setCurrentSession: (sessionId: string | null) => void
  updateProgress: (sessionId: string, pct: number) => void
  setReport: (sessionId: string, report: string) => void
}

export const useResearchStore = create<ResearchState>()((set) => ({
  sessions: [],
  currentSessionId: null,

  startResearch: async (topic: string) => {
    const response = await api.post('/api/research/start', { topic })
    if (!response.ok) throw new Error('启动研究失败')
    const data = await response.json() as {
      session_id: string
      thread_id: string
      is_cold_start: boolean
      message: string
    }
    const session: ResearchSession = {
      sessionId: data.session_id,
      threadId: data.thread_id,
      topic,
      status: 'pending',
      progressPct: 0,
      report: null,
      isColdStart: data.is_cold_start,
    }
    set((state) => ({
      sessions: [...state.sessions, session],
      currentSessionId: session.sessionId,
    }))
    return session
  },

  setCurrentSession: (sessionId) => set({ currentSessionId: sessionId }),

  updateProgress: (sessionId, pct) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.sessionId === sessionId
          ? { ...s, progressPct: pct, status: pct === 100 ? 'completed' : 'running' }
          : s,
      ),
    })),

  setReport: (sessionId, report) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.sessionId === sessionId ? { ...s, report, status: 'completed' } : s,
      ),
    })),
}))
