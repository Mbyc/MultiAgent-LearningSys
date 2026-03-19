import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import ChatBubbles from '@/components/feynman/ChatBubbles'
import SessionControls from '@/components/feynman/SessionControls'
import VoiceInput from '@/components/feynman/VoiceInput'
import { useWebSocket } from '@/hooks/useWebSocket'
import { formatSocketState } from '@/lib/ui-text'
import { useFeynmanStore } from '@/stores/feynmanStore'
import { useKnowledgeStore } from '@/stores/knowledgeStore'

export default function FeynmanPage() {
  const { knowledgeNodeId } = useParams()

  const knowledgeNodes = useKnowledgeStore((state) => state.nodes)
  const fetchMap = useKnowledgeStore((state) => state.fetchMap)
  const knowledgeError = useKnowledgeStore((state) => state.error)

  const session = useFeynmanStore((state) => state.session)
  const isBusy = useFeynmanStore((state) => state.isBusy)
  const error = useFeynmanStore((state) => state.error)
  const startSession = useFeynmanStore((state) => state.startSession)
  const sendMessage = useFeynmanStore((state) => state.sendMessage)
  const endSession = useFeynmanStore((state) => state.endSession)
  const consumeSocketEvent = useFeynmanStore((state) => state.consumeSocketEvent)
  const reset = useFeynmanStore((state) => state.reset)
  const clearError = useFeynmanStore((state) => state.clearError)

  const [selectedKnowledgeNodeId, setSelectedKnowledgeNodeId] = useState<string | ''>(
    knowledgeNodeId ?? '',
  )
  const [draft, setDraft] = useState('')

  const { readyState } = useWebSocket(session?.threadId ?? null, {
    onMessage: consumeSocketEvent,
  })

  useEffect(() => {
    void fetchMap()
  }, [fetchMap])

  useEffect(() => {
    if (knowledgeNodeId) {
      setSelectedKnowledgeNodeId(knowledgeNodeId)
    }
  }, [knowledgeNodeId])

  async function handleStartSession() {
    if (!selectedKnowledgeNodeId) {
      return
    }

    try {
      await startSession(selectedKnowledgeNodeId)
      setDraft('')
    } catch {
      return
    }
  }

  async function handleSendMessage() {
    if (!draft.trim()) {
      return
    }

    try {
      await sendMessage(draft)
      setDraft('')
    } catch {
      return
    }
  }

  async function handleEndSession() {
    try {
      await endSession()
    } catch {
      return
    }
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[0.85fr_1.15fr]">
      <section className="space-y-4">
        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">会话设置</p>
          <h3 className="mt-2 text-2xl font-semibold text-slate-950">选择知识节点</h3>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            从已有图谱节点开始。点击“开始会话”后，小学生代理会先用中文提问；你每回答一轮，导师都会给出反馈并继续追问。
          </p>

          <label className="mt-6 block">
            <span className="mb-2 block text-sm font-medium text-slate-700">知识节点</span>
            <select
              value={selectedKnowledgeNodeId}
              onChange={(event) => setSelectedKnowledgeNodeId(event.target.value)}
              className="w-full rounded-[24px] border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-slate-950"
            >
              <option value="">选择一个节点</option>
              {knowledgeNodes.map((node) => (
                <option key={node.id} value={node.id}>
                  {node.title}
                </option>
              ))}
            </select>
          </label>

          <div className="mt-5 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => {
                void handleStartSession()
              }}
              disabled={!selectedKnowledgeNodeId || isBusy}
              className="rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {session ? '重新开始会话' : '开始会话'}
            </button>
            <Link
              to="/app/knowledge"
              className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              查看图谱
            </Link>
            <Link
              to="/app/settings"
              className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              模型设置
            </Link>
          </div>
        </article>

        {knowledgeError ? (
          <article className="rounded-[24px] border border-amber-200 bg-amber-50 px-5 py-4 text-sm text-amber-800">
            {knowledgeError}
          </article>
        ) : null}

        {error ? (
          <article className="rounded-[24px] border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">
            <div className="flex items-start justify-between gap-4">
              <span>{error}</span>
              <button
                type="button"
                onClick={clearError}
                className="text-xs font-medium uppercase tracking-[0.18em]"
              >
                关闭
              </button>
            </div>
          </article>
        ) : null}

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">练习方式</p>
          <div className="mt-4 space-y-3">
            {[
              '第一轮由小学生代理先提问，你不用自己找开场白。',
              '每次回答后，导师代理会给出中文反馈，并指出下一步应该补什么。',
              '如果浏览器支持语音识别，可以直接口述答案；系统会自动写进输入框。',
            ].map((item) => (
              <div
                key={item}
                className="rounded-3xl bg-white/70 px-4 py-4 text-sm leading-6 text-slate-700"
              >
                {item}
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className="glass-panel flex min-h-[780px] flex-col rounded-[28px] p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/40 pb-4">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">对话</p>
            <h3 className="mt-2 text-xl font-semibold text-slate-950">
              {session?.topic ?? '暂无进行中的费曼会话'}
            </h3>
          </div>

          {session ? (
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-white px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
                轮次 {session.dialogDepth}
              </span>
              <span className="rounded-full bg-white px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
                连接 {formatSocketState(readyState)}
              </span>
              {session.sessionComplete ? (
                <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-emerald-700">
                  已结束
                </span>
              ) : null}
            </div>
          ) : null}
        </div>

        <ChatBubbles messages={session?.messages ?? []} hasSession={!!session} isBusy={isBusy} />

        {session?.endMessage ? (
          <div className="mt-4 rounded-[24px] border border-emerald-200 bg-emerald-50 px-4 py-4 text-sm text-emerald-800">
            {session.endMessage}
            {session.summaryId ? (
              <div className="mt-2 text-xs uppercase tracking-[0.18em] text-emerald-700">
                摘要 ID {session.summaryId}
              </div>
            ) : null}
          </div>
        ) : null}

        <SessionControls
          draft={draft}
          isBusy={isBusy}
          disabled={!session || session.sessionComplete}
          onDraftChange={setDraft}
          onSend={() => {
            void handleSendMessage()
          }}
          onEnd={() => {
            void handleEndSession()
          }}
          onReset={reset}
          voiceInput={
            <VoiceInput
              disabled={!session || session.sessionComplete}
              onTranscript={(text) => {
                setDraft((current) => `${current}${current ? ' ' : ''}${text}`)
              }}
            />
          }
        />
      </section>
    </div>
  )
}
