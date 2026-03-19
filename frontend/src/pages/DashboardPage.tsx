import { useEffect } from 'react'
import { Link } from 'react-router-dom'

import {
  formatResearchNodeLabel,
  formatResearchStatus,
  formatReviewStatus,
} from '@/lib/ui-text'
import { useKnowledgeStore } from '@/stores/knowledgeStore'
import { useResearchStore } from '@/stores/researchStore'

function formatTime(value: string | null) {
  if (!value) {
    return '尚未完成'
  }

  return new Intl.DateTimeFormat('zh-CN', {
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
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">当前状态</p>
          <h3 className="mt-3 text-3xl font-semibold text-slate-950">
            研究与讲解流程已经和后端打通。
          </h3>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-600">
            这里是快速控制台：查看图谱覆盖、直接发起研究，或继续复习掌握度较低的节点。
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/app/research"
              className="inline-flex items-center justify-center rounded-full bg-sky-600 px-5 py-2.5 text-sm font-semibold text-white shadow-[0_12px_28px_rgba(2,132,199,0.28)] transition hover:bg-sky-500"
            >
              发起研究
            </Link>
            <Link
              to="/app/knowledge"
              className="inline-flex items-center justify-center rounded-full border border-slate-200 bg-white px-5 py-2.5 text-sm font-semibold text-slate-800 shadow-sm transition hover:bg-slate-50"
            >
              查看图谱
            </Link>
          </div>
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">复习压力</p>
          <div className="mt-4 grid gap-3">
            {reviewQueue.length === 0 ? (
              <div className="rounded-3xl bg-emerald-50 px-4 py-5 text-sm text-emerald-700">
                当前没有待复习条目。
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
                    {formatReviewStatus(item.status)}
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
          { label: '知识节点', value: `${nodes.length}` },
          { label: '平均掌握度', value: `${averageMastery}%` },
          { label: '待复习节点', value: `${reviewCount}` },
          { label: '已掌握节点', value: `${masteredCount}` },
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
              <p className="text-xs uppercase tracking-[0.3em] text-slate-500">最近研究</p>
              <h3 className="mt-2 text-xl font-semibold text-slate-950">最新会话</h3>
            </div>
            <Link to="/app/research" className="text-sm font-medium text-slate-700 underline">
              打开工作台
            </Link>
          </div>

          <div className="mt-5 space-y-3">
            {recentSessions.length === 0 ? (
              <div className="rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
                暂无研究会话。
              </div>
            ) : (
              recentSessions.map((session) => (
                <div key={session.sessionId} className="rounded-3xl bg-white/70 px-4 py-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-semibold text-slate-900">{session.topic}</div>
                      <div className="mt-1 text-sm text-slate-600">
                        {formatResearchNodeLabel(session.currentNode)} · {session.progressPct}%
                      </div>
                    </div>
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
                      {formatResearchStatus(session.status)}
                    </span>
                  </div>
                  <div className="mt-3 text-xs text-slate-500">
                    完成时间：{formatTime(session.completedAt)}
                  </div>
                </div>
              ))
            )}
          </div>
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">运行路径</p>
          <h3 className="mt-2 text-xl font-semibold text-slate-950">当前已经接通的能力</h3>
          <div className="mt-5 space-y-3">
            {[
              'JWT 登录、注册、刷新和登出已经接到后端鉴权路由。',
              '研究会话会保存在本地，并持续和后端状态接口同步。',
              '知识图谱与复习队列都从受保护的 API 接口加载。',
              '费曼练习从选定节点开始，并在结束时更新 BKT 状态。',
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
    </div>
  )
}
