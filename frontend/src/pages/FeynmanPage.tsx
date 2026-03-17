import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { useFeynmanStore } from '@/stores/feynmanStore'
import { useKnowledgeStore } from '@/stores/knowledgeStore'

type RecognitionInstance = {
  continuous: boolean
  interimResults: boolean
  lang: string
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
  onerror: ((event: { error?: string }) => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}

type RecognitionConstructor = new () => RecognitionInstance

function resolveRecognition(): RecognitionConstructor | null {
  const speechWindow = window as Window & {
    SpeechRecognition?: RecognitionConstructor
    webkitSpeechRecognition?: RecognitionConstructor
  }

  return speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition ?? null
}

function bubbleTone(speaker: 'user' | 'student_agent' | 'teacher_agent') {
  if (speaker === 'user') {
    return 'ml-auto bg-slate-950 text-white'
  }
  if (speaker === 'teacher_agent') {
    return 'mr-auto bg-rose-50 text-rose-900'
  }
  return 'mr-auto bg-emerald-50 text-emerald-900'
}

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
  const reset = useFeynmanStore((state) => state.reset)
  const clearError = useFeynmanStore((state) => state.clearError)

  const [selectedKnowledgeNodeId, setSelectedKnowledgeNodeId] = useState<string | ''>(
    knowledgeNodeId ?? '',
  )
  const [draft, setDraft] = useState('')
  const [isListening, setIsListening] = useState(false)
  const recognitionRef = useRef<RecognitionInstance | null>(null)

  useEffect(() => {
    void fetchMap()
  }, [fetchMap])

  useEffect(() => {
    if (knowledgeNodeId) {
      setSelectedKnowledgeNodeId(knowledgeNodeId)
    }
  }, [knowledgeNodeId])

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop()
    }
  }, [])

  async function handleStartSession() {
    if (!selectedKnowledgeNodeId) {
      return
    }

    try {
      await startSession(selectedKnowledgeNodeId)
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

  function handleVoiceCapture() {
    const Recognition = resolveRecognition()

    if (!Recognition) {
      clearError()
      return
    }

    if (isListening) {
      recognitionRef.current?.stop()
      return
    }

    const recognition = new Recognition()
    recognition.continuous = false
    recognition.interimResults = false
    recognition.lang = navigator.language || 'en-US'
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0]?.transcript ?? '')
        .join(' ')
        .trim()

      if (transcript) {
        setDraft((current) => `${current}${current ? ' ' : ''}${transcript}`)
      }
    }
    recognition.onerror = () => {
      setIsListening(false)
    }
    recognition.onend = () => {
      setIsListening(false)
      recognitionRef.current = null
    }

    recognitionRef.current = recognition
    setIsListening(true)
    recognition.start()
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[0.85fr_1.15fr]">
      <section className="space-y-4">
        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Session setup</p>
          <h3 className="mt-2 text-2xl font-semibold text-slate-950">Choose a knowledge node</h3>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            Start from an existing graph node. Each turn posts to the backend Feynman endpoint, and
            ending the session triggers summary plus evaluation.
          </p>

          <label className="mt-6 block">
            <span className="mb-2 block text-sm font-medium text-slate-700">Knowledge node</span>
            <select
              value={selectedKnowledgeNodeId}
              onChange={(event) => setSelectedKnowledgeNodeId(event.target.value)}
              className="w-full rounded-[24px] border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-slate-950"
            >
              <option value="">Select a node</option>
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
              {session ? 'Restart session' : 'Start Feynman session'}
            </button>
            <Link
              to="/app/knowledge"
              className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              View map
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
                Dismiss
              </button>
            </div>
          </article>
        ) : null}

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Guidance</p>
          <div className="mt-4 space-y-3">
            {[
              'Use browser dictation if your browser exposes SpeechRecognition.',
              'The student agent asks follow-up questions and the teacher agent intervenes when needed.',
              'Ending the session triggers summary storage and BKT updates for the active node.',
            ].map((item) => (
              <div key={item} className="rounded-3xl bg-white/70 px-4 py-4 text-sm leading-6 text-slate-700">
                {item}
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className="glass-panel flex min-h-[780px] flex-col rounded-[28px] p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/40 pb-4">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Dialogue</p>
            <h3 className="mt-2 text-xl font-semibold text-slate-950">
              {session?.topic ?? 'No active Feynman session'}
            </h3>
          </div>

          {session ? (
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-white px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
                depth {session.dialogDepth}
              </span>
              {session.sessionComplete ? (
                <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-emerald-700">
                  completed
                </span>
              ) : null}
            </div>
          ) : null}
        </div>

        <div className="mt-5 flex-1 space-y-4 overflow-auto pr-1">
          {!session ? (
            <div className="flex h-full items-center justify-center rounded-[26px] bg-white/60 px-6 text-center text-sm leading-7 text-slate-600">
              Pick a knowledge node and start a session. Messages will be appended here after each
              backend turn.
            </div>
          ) : session.messages.length === 0 ? (
            <div className="rounded-[26px] bg-white/60 px-5 py-5 text-sm leading-7 text-slate-600">
              Session is ready. Explain the concept in your own words to start the tutor loop.
            </div>
          ) : (
            session.messages.map((message) => (
              <div key={message.id} className={`max-w-[85%] rounded-[24px] px-4 py-4 ${bubbleTone(message.speaker)}`}>
                <div className="text-[11px] uppercase tracking-[0.22em] opacity-70">
                  {message.speaker.replace('_', ' ')}
                </div>
                <div className="mt-2 whitespace-pre-wrap text-sm leading-7">{message.content}</div>
              </div>
            ))
          )}
        </div>

        {session?.endMessage ? (
          <div className="mt-4 rounded-[24px] border border-emerald-200 bg-emerald-50 px-4 py-4 text-sm text-emerald-800">
            {session.endMessage}
            {session.summaryId ? (
              <div className="mt-2 text-xs uppercase tracking-[0.18em] text-emerald-700">
                summary id {session.summaryId}
              </div>
            ) : null}
          </div>
        ) : null}

        <div className="mt-5 border-t border-white/40 pt-4">
          <textarea
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            rows={4}
            disabled={!session || session.sessionComplete || isBusy}
            placeholder="Explain the concept in your own words..."
            className="w-full rounded-[24px] border border-slate-200 bg-white px-4 py-3 text-sm leading-6 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-slate-950 disabled:cursor-not-allowed disabled:opacity-60"
          />

          <div className="mt-4 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={handleVoiceCapture}
              disabled={!session || session.sessionComplete}
              className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isListening ? 'Stop dictation' : 'Use dictation'}
            </button>

            <button
              type="button"
              onClick={() => {
                void handleSendMessage()
              }}
              disabled={!session || session.sessionComplete || isBusy || !draft.trim()}
              className="rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              Send message
            </button>

            <button
              type="button"
              onClick={() => {
                void handleEndSession()
              }}
              disabled={!session || session.sessionComplete || isBusy}
              className="rounded-full bg-rose-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-rose-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              End session
            </button>

            <button
              type="button"
              onClick={reset}
              className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              Clear local state
            </button>
          </div>
        </div>
      </section>
    </div>
  )
}
