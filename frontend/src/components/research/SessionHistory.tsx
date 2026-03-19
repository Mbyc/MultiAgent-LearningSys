import { formatResearchNodeLabel, formatResearchStatus } from '@/lib/ui-text'
import type { ResearchSession } from '@/stores/researchStore'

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

interface Props {
  sessions: ResearchSession[]
  currentSessionId: string | null
  onSelect: (sessionId: string) => void
}

export default function SessionHistory({ sessions, currentSessionId, onSelect }: Props) {
  return (
    <article className="glass-panel rounded-[28px] p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">历史记录</p>
          <h3 className="mt-2 text-xl font-semibold text-slate-950">已保存会话</h3>
        </div>
        <span className="rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-600">
          共 {sessions.length} 条
        </span>
      </div>

      <div className="mt-5 space-y-3">
        {sessions.length === 0 ? (
          <div className="rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
            本地还没有研究会话。
          </div>
        ) : (
          sessions.map((session) => (
            <button
              key={session.sessionId}
              type="button"
              onClick={() => onSelect(session.sessionId)}
              className={[
                'block w-full rounded-3xl px-4 py-4 text-left transition',
                currentSessionId === session.sessionId
                  ? 'bg-slate-950 text-white'
                  : 'bg-white/70 text-slate-700 hover:bg-white',
              ].join(' ')}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="font-semibold">{session.topic}</div>
                  <div className="mt-1 text-sm opacity-80">
                    {formatResearchNodeLabel(session.currentNode)} · {session.progressPct}%
                  </div>
                </div>
                <span
                  className={[
                    'rounded-full px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.2em]',
                    currentSessionId === session.sessionId
                      ? 'bg-white/15 text-white'
                      : sessionTone(session.status),
                  ].join(' ')}
                >
                  {formatResearchStatus(session.status)}
                </span>
              </div>
            </button>
          ))
        )}
      </div>
    </article>
  )
}
