import { formatResearchNodeLabel, formatResearchStatus, formatSocketState } from '@/lib/ui-text'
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
  session: ResearchSession | null
  connectionState: 'idle' | 'connecting' | 'open' | 'closed'
}

export default function ResearchProgress({ session, connectionState }: Props) {
  return (
    <article className="glass-panel rounded-[28px] p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">当前会话</p>
          <h3 className="mt-2 text-xl font-semibold text-slate-950">
            {session?.topic ?? '请选择或新建一个会话'}
          </h3>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {session ? (
            <span
              className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] ${sessionTone(session.status)}`}
            >
              {formatResearchStatus(session.status)}
            </span>
          ) : null}
          <span className="rounded-full bg-white px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
            连接 {formatSocketState(connectionState)}
          </span>
        </div>
      </div>

      {session ? (
        <div className="mt-6 space-y-5">
          <div>
            <div className="mb-2 flex items-center justify-between text-sm text-slate-600">
              <span>{formatResearchNodeLabel(session.currentNode)}</span>
              <span>{session.progressPct}%</span>
            </div>
            <div className="h-3 rounded-full bg-slate-200">
              <div
                className="h-3 rounded-full bg-slate-950 transition-all"
                style={{ width: `${session.progressPct}%` }}
              />
            </div>
          </div>

          <div className="rounded-3xl bg-white/75 px-4 py-4 text-sm leading-6 text-slate-700">
            {session.statusMessage ?? '进度事件会通过 WebSocket 推送，并由状态接口兜底校准。'}
          </div>

          {session.isColdStart ? (
            <div className="rounded-3xl border border-amber-200 bg-amber-50 px-4 py-4 text-sm text-amber-800">
              检测到冷启动：本次会话开始时，用户知识库还是空的。
            </div>
          ) : null}
        </div>
      ) : (
        <div className="mt-6 rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
          从左侧面板发起会话后，这里会展示任务进度并加载最终报告。
        </div>
      )}
    </article>
  )
}
