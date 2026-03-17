/**
 * 费曼对话状态管理（Zustand）
 *
 * 完整实现见 Phase 5 (T5.2)
 */

import { create } from 'zustand'

export type Speaker = 'user' | 'student_agent' | 'teacher_agent'

export interface ChatMessage {
  id: string
  speaker: Speaker
  content: string
  timestamp: number
  isStreaming?: boolean
}

interface FeynmanState {
  threadId: string | null
  topic: string | null
  messages: ChatMessage[]
  dialogDepth: number
  sessionComplete: boolean
  setSession: (threadId: string, topic: string) => void
  addMessage: (msg: ChatMessage) => void
  updateLastMessage: (content: string) => void
  finishStreaming: () => void
  endSession: () => void
  reset: () => void
}

export const useFeynmanStore = create<FeynmanState>()((set) => ({
  threadId: null,
  topic: null,
  messages: [],
  dialogDepth: 0,
  sessionComplete: false,

  setSession: (threadId, topic) =>
    set({ threadId, topic, messages: [], dialogDepth: 0, sessionComplete: false }),

  addMessage: (msg) =>
    set((state) => ({
      messages: [...state.messages, msg],
      dialogDepth: msg.speaker === 'user' ? state.dialogDepth + 1 : state.dialogDepth,
    })),

  updateLastMessage: (content) =>
    set((state) => {
      const msgs = [...state.messages]
      if (msgs.length > 0) {
        msgs[msgs.length - 1] = { ...msgs[msgs.length - 1], content }
      }
      return { messages: msgs }
    }),

  finishStreaming: () =>
    set((state) => {
      const msgs = state.messages.map((m, i) =>
        i === state.messages.length - 1 ? { ...m, isStreaming: false } : m,
      )
      return { messages: msgs }
    }),

  endSession: () => set({ sessionComplete: true }),

  reset: () =>
    set({ threadId: null, topic: null, messages: [], dialogDepth: 0, sessionComplete: false }),
}))
