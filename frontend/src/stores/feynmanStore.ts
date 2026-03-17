import { create } from 'zustand'

import { requestJsonWithAuth } from '@/lib/api-client'

export type Speaker = 'user' | 'student_agent' | 'teacher_agent'

export interface ChatMessage {
  id: string
  speaker: Speaker
  content: string
  timestamp: string
}

export interface FeynmanSession {
  threadId: string
  topic: string
  knowledgeNodeId: string
  messages: ChatMessage[]
  dialogDepth: number
  sessionComplete: boolean
  summaryId: string | null
  endMessage: string | null
}

interface StartFeynmanResponse {
  thread_id: string
  topic: string
  knowledge_node_id: string
}

interface FeynmanMessageResponse {
  speaker: Speaker
  content: string
  dialog_depth: number
}

interface EndFeynmanResponse {
  thread_id: string
  summary_id: string | null
  message: string
}

interface FeynmanState {
  session: FeynmanSession | null
  isBusy: boolean
  error: string | null
  startSession: (knowledgeNodeId: string) => Promise<void>
  sendMessage: (content: string) => Promise<void>
  endSession: () => Promise<void>
  reset: () => void
  clearError: () => void
}

function makeMessage(speaker: Speaker, content: string): ChatMessage {
  const id =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${speaker}-${Date.now()}`

  return {
    id,
    speaker,
    content,
    timestamp: new Date().toISOString(),
  }
}

export const useFeynmanStore = create<FeynmanState>()((set, get) => ({
  session: null,
  isBusy: false,
  error: null,

  startSession: async (knowledgeNodeId) => {
    set({ isBusy: true, error: null })

    try {
      const payload = await requestJsonWithAuth<StartFeynmanResponse>('/api/feynman/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ knowledge_node_id: knowledgeNodeId }),
      })

      set({
        session: {
          threadId: payload.thread_id,
          topic: payload.topic,
          knowledgeNodeId: payload.knowledge_node_id,
          messages: [],
          dialogDepth: 0,
          sessionComplete: false,
          summaryId: null,
          endMessage: null,
        },
        isBusy: false,
      })
    } catch (error) {
      const nextError =
        error instanceof Error ? error : new Error('Failed to start Feynman session.')
      set({
        isBusy: false,
        error: nextError.message,
      })
      throw nextError
    }
  },

  sendMessage: async (content) => {
    const activeSession = get().session
    if (!activeSession || !content.trim()) {
      return
    }

    const userMessage = makeMessage('user', content.trim())

    set((state) => ({
      session: state.session
        ? {
            ...state.session,
            messages: [...state.session.messages, userMessage],
          }
        : null,
      isBusy: true,
      error: null,
    }))

    try {
      const payload = await requestJsonWithAuth<FeynmanMessageResponse>('/api/feynman/message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          thread_id: activeSession.threadId,
          content: content.trim(),
        }),
      })

      set((state) => ({
        session: state.session
          ? {
              ...state.session,
              dialogDepth: payload.dialog_depth,
              messages: [
                ...state.session.messages,
                makeMessage(payload.speaker, payload.content),
              ],
            }
          : null,
        isBusy: false,
      }))
    } catch (error) {
      const nextError = error instanceof Error ? error : new Error('Failed to send message.')
      set({
        isBusy: false,
        error: nextError.message,
      })
      throw nextError
    }
  },

  endSession: async () => {
    const activeSession = get().session
    if (!activeSession) {
      return
    }

    set({ isBusy: true, error: null })

    try {
      const payload = await requestJsonWithAuth<EndFeynmanResponse>('/api/feynman/end', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ thread_id: activeSession.threadId }),
      })

      set((state) => ({
        session: state.session
          ? {
              ...state.session,
              sessionComplete: true,
              summaryId: payload.summary_id,
              endMessage: payload.message,
            }
          : null,
        isBusy: false,
      }))
    } catch (error) {
      const nextError = error instanceof Error ? error : new Error('Failed to end session.')
      set({
        isBusy: false,
        error: nextError.message,
      })
      throw nextError
    }
  },

  reset: () =>
    set({
      session: null,
      isBusy: false,
      error: null,
    }),

  clearError: () => set({ error: null }),
}))
