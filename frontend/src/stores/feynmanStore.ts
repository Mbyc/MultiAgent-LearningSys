import { create } from 'zustand'

import type {
  EndFeynmanResponse,
  FeynmanMessageResponse,
  FeynmanReplyEvent,
  Speaker,
  StartFeynmanResponse,
} from '@/lib/api-types'
import { requestJsonWithAuth } from '@/lib/api-client'

export interface ChatMessage {
  id: string
  speaker: Speaker
  content: string
  timestamp: string
  isStreaming?: boolean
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

interface FeynmanState {
  session: FeynmanSession | null
  isBusy: boolean
  error: string | null
  startSession: (knowledgeNodeId: string) => Promise<void>
  sendMessage: (content: string) => Promise<void>
  endSession: () => Promise<void>
  consumeSocketEvent: (payload: unknown) => void
  reset: () => void
  clearError: () => void
}

type FeynmanSetState = (
  partial:
    | Partial<FeynmanState>
    | FeynmanState
    | ((state: FeynmanState) => Partial<FeynmanState> | FeynmanState),
) => void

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

let activeStreamTimer: number | null = null

function clearStreamTimer() {
  if (activeStreamTimer !== null) {
    window.clearInterval(activeStreamTimer)
    activeStreamTimer = null
  }
}

function findLatestAgentMessage(messages: ChatMessage[]) {
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    if (messages[index].speaker !== 'user') {
      return messages[index]
    }
  }

  return null
}

function hasActiveStream(messages: ChatMessage[]) {
  return messages.some((message) => message.isStreaming)
}

function startReplyStream(
  set: FeynmanSetState,
  speaker: Speaker,
  fullContent: string,
  dialogDepth: number,
) {
  clearStreamTimer()
  const streamingMessage = makeMessage(speaker, '')

  set((state) => ({
    session: state.session
      ? {
          ...state.session,
          dialogDepth,
          messages: [...state.session.messages, { ...streamingMessage, isStreaming: true }],
        }
      : null,
    isBusy: true,
  }))

  let cursor = 0
  const step = Math.max(1, Math.ceil(fullContent.length / 24))

  activeStreamTimer = window.setInterval(() => {
    cursor = Math.min(fullContent.length, cursor + step)
    const nextContent = fullContent.slice(0, cursor)
    const completed = cursor >= fullContent.length

    set((state) => ({
      session: state.session
        ? {
            ...state.session,
            dialogDepth,
            messages: state.session.messages.map((message) =>
              message.id === streamingMessage.id
                ? {
                    ...message,
                    content: nextContent,
                    isStreaming: !completed,
                  }
                : message,
            ),
          }
        : null,
    }))

    if (completed) {
      clearStreamTimer()
      set({ isBusy: false })
    }
  }, 36)
}

export const useFeynmanStore = create<FeynmanState>()((set, get) => ({
  session: null,
  isBusy: false,
  error: null,

  startSession: async (knowledgeNodeId) => {
    clearStreamTimer()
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
          messages: [makeMessage(payload.opening_speaker, payload.opening_message)],
          dialogDepth: payload.dialog_depth,
          sessionComplete: false,
          summaryId: null,
          endMessage: null,
        },
        isBusy: false,
      })
    } catch (error) {
      const nextError = error instanceof Error ? error : new Error('开始费曼会话失败。')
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

      await new Promise((resolve) => {
        window.setTimeout(resolve, 140)
      })

      const latestSession = get().session
      if (!latestSession) {
        set({ isBusy: false })
        return
      }

      const latestAgentMessage = findLatestAgentMessage(latestSession.messages)
      const streamAlreadyActive = hasActiveStream(latestSession.messages)
      const alreadyCaptured =
        latestAgentMessage?.speaker === payload.speaker &&
        latestAgentMessage.content === payload.content

      if (streamAlreadyActive || alreadyCaptured) {
        set((state) => ({
          session: state.session
            ? {
                ...state.session,
                dialogDepth: payload.dialog_depth,
              }
            : null,
          isBusy: streamAlreadyActive,
        }))
        return
      }

      startReplyStream(set, payload.speaker, payload.content, payload.dialog_depth)
    } catch (error) {
      const nextError = error instanceof Error ? error : new Error('发送消息失败。')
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
      const nextError = error instanceof Error ? error : new Error('结束会话失败。')
      set({
        isBusy: false,
        error: nextError.message,
      })
      throw nextError
    }
  },

  consumeSocketEvent: (payload) => {
    if (!payload || typeof payload !== 'object') {
      return
    }

    const event = payload as Partial<FeynmanReplyEvent>
    if (event.kind !== 'feynman_reply' || !event.thread_id || !event.content || !event.speaker) {
      return
    }

    const activeSession = get().session
    if (!activeSession || activeSession.threadId !== event.thread_id) {
      return
    }

    const nextDialogDepth = event.dialog_depth ?? activeSession.dialogDepth
    const latestAgentMessage = findLatestAgentMessage(activeSession.messages)
    if (hasActiveStream(activeSession.messages)) {
      set((state) => ({
        session: state.session
          ? {
              ...state.session,
              dialogDepth: nextDialogDepth,
            }
          : null,
      }))
      return
    }

    const alreadyCaptured =
      latestAgentMessage?.speaker === event.speaker &&
      latestAgentMessage.content === event.content
    if (alreadyCaptured) {
      set((state) => ({
        session: state.session
          ? {
              ...state.session,
              dialogDepth: nextDialogDepth,
            }
          : null,
        isBusy: false,
      }))
      return
    }

    startReplyStream(set, event.speaker, event.content, nextDialogDepth)
  },

  reset: () => {
    clearStreamTimer()
    set({
      session: null,
      isBusy: false,
      error: null,
    })
  },

  clearError: () => set({ error: null }),
}))
