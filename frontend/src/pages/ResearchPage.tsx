import { FormEvent, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { useWebSocket } from '@/hooks/useWebSocket'
import { useResearchStore } from '@/stores/researchStore'

function sessionTone(status: string) {
  if (status === 'completed') {
    return 'bg-emerald-100 text-emerald-800'
  }
  if (status === 'failed') {
    return 'bg-rose-100 text-rose-800'
  }
  if (status === 'running') {
    return 'bg-amber-100 text-amber-800'
  }
  return 'bg-slate-100 text-slate-700'
}

export default function ResearchPage() {
  const sessions = useResearchStore((state) => state.sessions)
  const currentSessionId = useResearchStore((state) => state.currentSessionId)
  const error = useResearchStore((state) => state.error)
  const startResearch = useResearchStore((state) => state.startResearch)
  const setCurrentSession = useResearchStore((state) => state.setCurrentSession)
  const applyProgress = useResearchStore((state) => state.applyProgress)
  const syncSession = useResearchStore((state) => state.syncSession)
  const fetchReport = useResearchStore((state) => state.fetchReport)
  const clearError = useResearchStore((state) => state.clearError)

  const [topic, setTopic] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const currentSession =
    sessions.find((session) => session.sessionId === currentSessionId) ?? sessions[0] ?? null
  const liveSessionId =
    currentSession && ['pending', 'running'].includes(currentSession.status)
      ? currentSession.sessionId
      : null

  useEffect(() => {
    if (!currentSessionId && sessions.length > 0) {
      setCurrentSession(sessions[0].sessionId)
    }
  }, [currentSessionId, sessions, setCurrentSession])

  useWebSocket(liveSessionId, {
    onMessage: (payload) => {
      if (payload && typeof payload === 'object') {
        applyProgress(payload as Parameters<typeof applyProgress>[0])
      }
    },
  })

  useEffect(() => {
    if (!currentSession) {
      return undefined
    }

    void syncSession(currentSession.sessionId)

    if (!['pending', 'running'].includes(currentSession.status)) {
      return undefined
    }

    const timer = window.setInterval(() => {
      void syncSession(currentSession.sessionId)
    }, 2500)

    return () => {
      window.clearInterval(timer)
    }
  }, [currentSession?.sessionId, currentSession?.status, syncSession])

  useEffect(() => {
    if (currentSession?.status === 'completed' && !currentSession.report) {
      void fetchReport(currentSession.sessionId)
    }
  }, [currentSession?.report, currentSession?.sessionId, currentSession?.status, fetchReport])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!topic.trim()) {
      return
    }

    setIsSubmitting(true)

    try {
      const session = await startResearch(topic.trim())
      setCurrentSession(session.sessionId)
      setTopic('')
      void syncSession(session.sessionId)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[0.9fr_1.1fr]">
      <section className="space-y-4">
        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Kickoff</p>
          <h3 className="mt-2 text-2xl font-semibold text-slate-950">Start a research session</h3>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            The backend will enqueue a Celery task, publish progress events, and persist the final
            report plus graph nodes.
          </p>

          <form className="mt-6 space-y-4" onSubmit={(event) => void handleSubmit(event)}>
            <textarea
              value={topic}
              onChange={(event) => setTopic(event.target.value)}
              rows={4}
              placeholder="Example: Bayesian Knowledge Tracing foundations"
              className="w-full rounded-[24px] border border-slate-200 bg-white px-4 py-3 text-sm leading-6 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-slate-950"
            />
            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex items-center rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? 'Submitting...' : 'Start research'}
            </button>
          </form>
        </article>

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
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.3em] text-slate-500">History</p>
              <h3 className="mt-2 text-xl font-semibold text-slate-950">Saved sessions</h3>
            </div>
            <span className="rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-600">
              {sessions.length} total
            </span>
          </div>

          <div className="mt-5 space-y-3">
            {sessions.length === 0 ? (
              <div className="rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
                No local research sessions yet.
              </div>
            ) : (
              sessions.map((session) => (
                <button
                  key={session.sessionId}
                  type="button"
                  onClick={() => setCurrentSession(session.sessionId)}
                  className={[
                    'block w-full rounded-3xl px-4 py-4 text-left transition',
                    currentSession?.sessionId === session.sessionId
                      ? 'bg-slate-950 text-white'
                      : 'bg-white/70 text-slate-700 hover:bg-white',
                  ].join(' ')}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-semibold">{session.topic}</div>
                      <div className="mt-1 text-sm opacity-80">
                        {session.currentNode ?? 'queued'} · {session.progressPct}%
                      </div>
                    </div>
                    <span
                      className={[
                        'rounded-full px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.2em]',
                        currentSession?.sessionId === session.sessionId
                          ? 'bg-white/15 text-white'
                          : sessionTone(session.status),
                      ].join(' ')}
                    >
                      {session.status}
                    </span>
                  </div>
                </button>
              ))
            )}
          </div>
        </article>
      </section>

      <section className="space-y-4">
        <article className="glass-panel rounded-[28px] p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Live session</p>
              <h3 className="mt-2 text-xl font-semibold text-slate-950">
                {currentSession?.topic ?? 'Select or start a session'}
              </h3>
            </div>
            {currentSession ? (
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] ${sessionTone(currentSession.status)}`}
              >
                {currentSession.status}
              </span>
            ) : null}
          </div>

          {currentSession ? (
            <div className="mt-6 space-y-5">
              <div>
                <div className="mb-2 flex items-center justify-between text-sm text-slate-600">
                  <span>{currentSession.currentNode ?? 'queued'}</span>
                  <span>{currentSession.progressPct}%</span>
                </div>
                <div className="h-3 rounded-full bg-slate-200">
                  <div
                    className="h-3 rounded-full bg-slate-950 transition-all"
                    style={{ width: `${currentSession.progressPct}%` }}
                  />
                </div>
              </div>

              <div className="rounded-3xl bg-white/75 px-4 py-4 text-sm leading-6 text-slate-700">
                {currentSession.statusMessage ??
                  'Progress events are streamed over WebSocket and reconciled by the status endpoint.'}
              </div>

              {currentSession.isColdStart ? (
                <div className="rounded-3xl border border-amber-200 bg-amber-50 px-4 py-4 text-sm text-amber-800">
                  Cold start detected. The backend reported that this user knowledge base was empty
                  when the session started.
                </div>
              ) : null}
            </div>
          ) : (
            <div className="mt-6 rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
              Start a session from the left panel to watch task progress and load the report.
            </div>
          )}
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Report</p>
              <h3 className="mt-2 text-xl font-semibold text-slate-950">Final output</h3>
            </div>
            <Link to="/app/knowledge" className="text-sm font-medium text-slate-700 underline">
              Open map
            </Link>
          </div>

          {currentSession?.report ? (
            <article className="markdown-card mt-5 max-h-[720px] overflow-auto rounded-[26px] bg-white px-5 py-5 text-sm leading-7 text-slate-700">
              <pre className="whitespace-pre-wrap font-sans">{currentSession.report}</pre>
            </article>
          ) : (
            <div className="mt-5 rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
              {currentSession?.status === 'failed'
                ? 'The session failed before a report was produced.'
                : 'The report will appear here once the backend session finishes.'}
            </div>
          )}
        </article>
      </section>
    </div>
  )
}
