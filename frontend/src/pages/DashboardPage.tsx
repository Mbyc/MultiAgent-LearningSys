import { useEffect } from 'react'
import { Link } from 'react-router-dom'

import { useKnowledgeStore } from '@/stores/knowledgeStore'
import { useResearchStore } from '@/stores/researchStore'

function formatTime(value: string | null) {
  if (!value) {
    return 'Not finished yet'
  }

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

export default function DashboardPage() {
  const nodes = useKnowledgeStore((state) => state.nodes)
  const reviewQueue = useKnowledgeStore((state) => state.reviewQueue)
  const fetchMap = useKnowledgeStore((state) => state.fetchMap)
  const fetchReviewQueue = useKnowledgeStore((state) => state.fetchReviewQueue)
  const knowledgeError = useKnowledgeStore((state) => state.error)
  const sessions = useResearchStore((state) => state.sessions)

  useEffect(() => {
    void fetchMap()
    void fetchReviewQueue()
  }, [fetchMap, fetchReviewQueue])

  const averageMastery =
    nodes.length > 0
      ? Math.round((nodes.reduce((total, node) => total + node.mastery, 0) / nodes.length) * 100)
      : 0
  const reviewCount = nodes.filter((node) => node.needsReview).length
  const masteredCount = nodes.filter((node) => node.mastery >= 0.75).length
  const recentSessions = sessions.slice(0, 3)

  return (
    <div className="space-y-4">
      <section className="grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Current state</p>
          <h3 className="mt-3 text-3xl font-semibold text-slate-950">
            The backend research and tutoring flows are connected.
          </h3>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-600">
            Use this dashboard as the quick control panel: inspect graph coverage, jump into a
            research run, or resume a node that slipped below the mastery threshold.
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/app/research"
              className="rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800"
            >
              Start research
            </Link>
            <Link
              to="/app/knowledge"
              className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              Inspect graph
            </Link>
          </div>
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Review pressure</p>
          <div className="mt-4 grid gap-3">
            {reviewQueue.length === 0 ? (
              <div className="rounded-3xl bg-emerald-50 px-4 py-5 text-sm text-emerald-700">
                No queued review items right now.
              </div>
            ) : (
              reviewQueue.slice(0, 3).map((item) => (
                <Link
                  key={item.id}
                  to={`/app/feynman/${item.knowledgeNodeId}`}
                  className="rounded-3xl bg-white/75 px-4 py-4 text-sm text-slate-700 transition hover:bg-white"
                >
                  <div className="font-semibold text-slate-900">{item.title}</div>
                  <div className="mt-1 text-xs uppercase tracking-[0.22em] text-slate-500">
                    {item.status}
                  </div>
                </Link>
              ))
            )}
          </div>
        </article>
      </section>

      {knowledgeError ? (
        <section className="rounded-[24px] border border-amber-200 bg-amber-50 px-5 py-4 text-sm text-amber-800">
          {knowledgeError}
        </section>
      ) : null}

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {[
          { label: 'Knowledge nodes', value: `${nodes.length}` },
          { label: 'Average mastery', value: `${averageMastery}%` },
          { label: 'Needs review', value: `${reviewCount}` },
          { label: 'Mastered nodes', value: `${masteredCount}` },
        ].map((item) => (
          <article key={item.label} className="glass-panel rounded-[24px] p-5">
            <p className="text-sm text-slate-500">{item.label}</p>
            <p className="mt-4 text-4xl font-semibold text-slate-950">{item.value}</p>
          </article>
        ))}
      </section>

      <section className="grid gap-4 xl:grid-cols-[1fr_1fr]">
        <article className="glass-panel rounded-[28px] p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Recent research</p>
              <h3 className="mt-2 text-xl font-semibold text-slate-950">Latest sessions</h3>
            </div>
            <Link to="/app/research" className="text-sm font-medium text-slate-700 underline">
              Open workspace
            </Link>
          </div>

          <div className="mt-5 space-y-3">
            {recentSessions.length === 0 ? (
              <div className="rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
                No research sessions stored yet.
              </div>
            ) : (
              recentSessions.map((session) => (
                <div key={session.sessionId} className="rounded-3xl bg-white/70 px-4 py-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-semibold text-slate-900">{session.topic}</div>
                      <div className="mt-1 text-sm text-slate-600">
                        {session.currentNode ?? 'Waiting'} · {session.progressPct}%
                      </div>
                    </div>
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
                      {session.status}
                    </span>
                  </div>
                  <div className="mt-3 text-xs text-slate-500">
                    Completed: {formatTime(session.completedAt)}
                  </div>
                </div>
              ))
            )}
          </div>
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Execution path</p>
          <h3 className="mt-2 text-xl font-semibold text-slate-950">What is live right now</h3>
          <div className="mt-5 space-y-3">
            {[
              'JWT login, register, refresh, and logout are wired to the backend auth routes.',
              'Research sessions persist locally and resync from the backend status endpoint.',
              'Knowledge graph and review queue are loaded from protected API endpoints.',
              'Feynman practice starts from a selected node and updates BKT state on session end.',
            ].map((item) => (
              <div key={item} className="rounded-3xl bg-white/70 px-4 py-4 text-sm leading-6 text-slate-700">
                {item}
              </div>
            ))}
          </div>
        </article>
      </section>
    </div>
  )
}
