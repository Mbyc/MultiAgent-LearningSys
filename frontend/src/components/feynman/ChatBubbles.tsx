import { useEffect, useRef } from 'react'

import { formatSpeakerLabel } from '@/lib/ui-text'
import type { ChatMessage } from '@/stores/feynmanStore'

const speakerStyles = {
  user: 'ml-auto bg-slate-950 text-white',
  student_agent: 'mr-auto bg-emerald-50 text-emerald-950 border border-emerald-200',
  teacher_agent: 'mr-auto bg-rose-50 text-rose-950 border border-rose-200',
} as const

interface Props {
  messages: ChatMessage[]
  hasSession: boolean
  isBusy: boolean
}

export default function ChatBubbles({ messages, hasSession, isBusy }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const element = containerRef.current
    if (!element) {
      return
    }

    element.scrollTo({
      top: element.scrollHeight,
      behavior: 'smooth',
    })
  }, [messages])

  return (
    <div ref={containerRef} className="mt-5 flex-1 space-y-4 overflow-auto pr-1">
      {!hasSession ? (
        <div className="flex h-full items-center justify-center rounded-[26px] bg-white/60 px-6 text-center text-sm leading-7 text-slate-600">
          先选择一个知识节点并开始会话。开始后，小学生代理会先提问，你再用自己的话作答。
        </div>
      ) : messages.length === 0 ? (
        <div className="rounded-[26px] bg-white/60 px-5 py-5 text-sm leading-7 text-slate-600">
          会话已准备好，系统会先给出一个开场问题。
        </div>
      ) : (
        messages.map((message) => (
          <div
            key={message.id}
            className={`max-w-[85%] rounded-[24px] px-4 py-4 ${speakerStyles[message.speaker]}`}
          >
            <div className="text-[11px] uppercase tracking-[0.22em] opacity-70">
              {formatSpeakerLabel(message.speaker)}
            </div>
            <div className="mt-2 whitespace-pre-wrap text-sm leading-7">
              {message.content}
              {message.isStreaming ? <span className="ml-1 inline-block animate-pulse">|</span> : null}
            </div>
          </div>
        ))
      )}

      {hasSession && isBusy && !messages.some((message) => message.isStreaming) ? (
        <div className="mr-auto inline-flex rounded-full bg-white px-4 py-2 text-sm text-slate-500 shadow-sm">
          智能体正在组织反馈...
        </div>
      ) : null}
    </div>
  )
}
