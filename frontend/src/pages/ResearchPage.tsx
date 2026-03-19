import { useEffect, useState, type FormEvent } from 'react'

import ResearchProgress from '@/components/research/ResearchProgress'
import ResearchResult from '@/components/research/ResearchResult'
import SessionHistory from '@/components/research/SessionHistory'
import TopicInput from '@/components/research/TopicInput'
import { useWebSocket } from '@/hooks/useWebSocket'
import { useResearchStore } from '@/stores/researchStore'

export default function ResearchPage() {
  const sessions = useResearchStore((state) => state.sessions)
  const currentSessionId = useResearchStore((state) => state.currentSessionId)
  const activeReportSessionId = useResearchStore((state) => state.activeReportSessionId)
  const activeReport = useResearchStore((state) => state.activeReport)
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
  const currentReport =
    currentSession?.sessionId === activeReportSessionId ? activeReport : null
  const liveSessionId =
    currentSession && ['pending', 'running'].includes(currentSession.status)
      ? currentSession.sessionId
      : null

  const { readyState } = useWebSocket(liveSessionId, {
    onMessage: (payload) => {
      if (payload && typeof payload === 'object') {
        applyProgress(payload as Parameters<typeof applyProgress>[0])
      }
    },
  })

  useEffect(() => {
    if (!currentSessionId && sessions.length > 0) {
      setCurrentSession(sessions[0].sessionId)
    }
  }, [currentSessionId, sessions, setCurrentSession])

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
    if (currentSession?.status === 'completed' && !currentReport) {
      void fetchReport(currentSession.sessionId)
    }
  }, [currentReport, currentSession?.sessionId, currentSession?.status, fetchReport])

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
        <TopicInput
          topic={topic}
          isSubmitting={isSubmitting}
          onTopicChange={setTopic}
          onSubmit={handleSubmit}
        />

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

        <SessionHistory
          sessions={sessions}
          currentSessionId={currentSession?.sessionId ?? null}
          onSelect={setCurrentSession}
        />
      </section>

      <section className="space-y-4">
        <ResearchProgress session={currentSession} connectionState={readyState} />
        <ResearchResult
          topic={currentSession?.topic ?? null}
          report={currentReport}
          status={currentSession?.status ?? null}
        />
      </section>
    </div>
  )
}
