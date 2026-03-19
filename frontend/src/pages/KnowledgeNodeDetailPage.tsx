import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import BKTRadarChart from '@/components/knowledge/BKTRadarChart'
import { requestJsonWithAuth } from '@/lib/api-client'
import type { KnowledgeNodeFullDetailResponse } from '@/lib/api-types'
import { formatKnowledgeLevel } from '@/lib/ui-text'
import { useKnowledgeStore, type BKTState, type KnowledgeNode } from '@/stores/knowledgeStore'

interface FullNodeDetail {
  node: KnowledgeNode
  bktState: BKTState | null
  summary: string | null
  metadata: Record<string, unknown>
}

const SUMMARY_PREVIEW_LIMIT = 3200

function toNodeDetail(payload: KnowledgeNodeFullDetailResponse): FullNodeDetail {
  return {
    node: {
      id: payload.node.id,
      title: payload.node.title,
      level: payload.node.level,
      mastery: payload.node.mastery,
      needsReview: payload.node.needs_review,
      position: payload.node.position,
      parentId: payload.node.parent_id ?? null,
    },
    bktState: payload.bkt_state
      ? {
          knowledgeNodeId: payload.bkt_state.knowledge_node_id,
          pLt: payload.bkt_state.p_lt,
          pL0: payload.bkt_state.p_l0,
          pT: payload.bkt_state.p_t,
          pG: payload.bkt_state.p_g,
          pS: payload.bkt_state.p_s,
          interactionCount: payload.bkt_state.interaction_count,
          lastInteraction: payload.bkt_state.last_interaction,
          needsReview: payload.bkt_state.needs_review,
        }
      : null,
    summary: payload.summary,
    metadata: payload.metadata,
  }
}

function renderMetadataValue(value: unknown) {
  if (value == null) {
    return '暂无'
  }

  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return String(value)
  }

  return JSON.stringify(value)
}

export default function KnowledgeNodeDetailPage() {
  const navigate = useNavigate()
  const { nodeId } = useParams<{ nodeId: string }>()
  const deleteNode = useKnowledgeStore((state) => state.deleteNode)

  const [detail, setDetail] = useState<FullNodeDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [isDeleting, setIsDeleting] = useState(false)
  const [showFullSummary, setShowFullSummary] = useState(false)

  useEffect(() => {
    let active = true

    async function loadDetail() {
      if (!nodeId) {
        setError('缺少知识节点 ID。')
        setLoading(false)
        return
      }

      setLoading(true)
      try {
        const payload = await requestJsonWithAuth<KnowledgeNodeFullDetailResponse>(
          `/api/knowledge/nodes/${nodeId}/full`,
        )
        if (!active) {
          return
        }
        setDetail(toNodeDetail(payload))
        setError(null)
      } catch (nextError) {
        if (!active) {
          return
        }
        setDetail(null)
        setError(nextError instanceof Error ? nextError.message : '加载节点详情失败。')
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    void loadDetail()

    return () => {
      active = false
    }
  }, [nodeId])

  const summaryText = detail?.summary ?? ''
  const previewSummary = useMemo(() => {
    if (summaryText.length <= SUMMARY_PREVIEW_LIMIT) {
      return summaryText
    }
    return `${summaryText.slice(0, SUMMARY_PREVIEW_LIMIT).trimEnd()}...`
  }, [summaryText])
  const displayedSummary = showFullSummary ? summaryText : previewSummary
  const canExpandSummary = summaryText.length > SUMMARY_PREVIEW_LIMIT

  async function handleDelete() {
    if (!detail) {
      return
    }

    const confirmed = window.confirm(`确认删除“${detail.node.title}”以及它的子节点吗？`)
    if (!confirmed) {
      return
    }

    setIsDeleting(true)
    try {
      await deleteNode(detail.node.id)
      void navigate('/app/knowledge', { replace: true })
    } finally {
      setIsDeleting(false)
    }
  }

  async function handleCopySummary() {
    if (!summaryText) {
      return
    }

    try {
      await navigator.clipboard.writeText(summaryText)
    } catch {
      // ignore clipboard failures in restricted environments
    }
  }

  if (loading) {
    return (
      <section className="glass-panel rounded-[28px] p-6">
        <p className="text-sm text-slate-600">正在加载节点详情...</p>
      </section>
    )
  }

  if (error || !detail) {
    return (
      <section className="glass-panel rounded-[28px] p-6">
        <div className="space-y-4">
          <p className="text-sm text-rose-700">{error ?? '未找到节点详情。'}</p>
          <Link
            to="/app/knowledge"
            className="inline-flex items-center justify-center rounded-full border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
          >
            返回图谱
          </Link>
        </div>
      </section>
    )
  }

  return (
    <div className="space-y-4">
      <section className="glass-panel rounded-[28px] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">知识节点详情页</p>
            <h2 className="mt-2 text-3xl font-semibold text-slate-950">{detail.node.title}</h2>
            <p className="mt-3 max-w-3xl text-sm leading-7 text-slate-600">
              这里默认用纯文本模式展示摘要，避免长篇 markdown 在浏览器主线程里同步解析后卡死。
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/app/knowledge"
              className="inline-flex items-center justify-center rounded-full border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              返回图谱
            </Link>
            <Link
              to={`/app/feynman/${detail.node.id}`}
              className="inline-flex items-center justify-center rounded-full bg-sky-600 px-4 py-2 text-sm font-semibold text-white shadow-[0_10px_24px_rgba(2,132,199,0.28)] transition hover:bg-sky-500"
            >
              围绕这个节点练习
            </Link>
            <button
              type="button"
              onClick={() => {
                void handleDelete()
              }}
              disabled={isDeleting}
              className="inline-flex items-center justify-center rounded-full bg-rose-600 px-4 py-2 text-sm font-semibold text-white shadow-[0_10px_24px_rgba(225,29,72,0.22)] transition hover:bg-rose-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isDeleting ? '删除中...' : '删除这个节点'}
            </button>
          </div>
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-[0.7fr_1.3fr]">
        <article className="glass-panel rounded-[28px] p-6">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-1">
            {[
              { label: '层级', value: formatKnowledgeLevel(detail.node.level) },
              { label: '掌握度', value: `${(detail.node.mastery * 100).toFixed(0)}%` },
              { label: '需要复习', value: detail.node.needsReview ? '是' : '否' },
              { label: '交互次数', value: `${detail.bktState?.interactionCount ?? 0}` },
            ].map((item) => (
              <div key={item.label} className="rounded-3xl bg-white/70 px-4 py-4">
                <div className="text-xs uppercase tracking-[0.22em] text-slate-500">{item.label}</div>
                <div className="mt-2 text-sm font-semibold text-slate-900">{item.value}</div>
              </div>
            ))}
          </div>

          <div className="mt-4">
            <BKTRadarChart state={detail.bktState} />
          </div>

          <div className="mt-4 rounded-3xl bg-white/70 px-4 py-4">
            <div className="text-xs uppercase tracking-[0.22em] text-slate-500">节点附加信息</div>
            <div className="mt-3 grid gap-3">
              {Object.entries(detail.metadata).length === 0 ? (
                <div className="text-sm text-slate-600">这个节点没有额外附加信息。</div>
              ) : (
                Object.entries(detail.metadata).map(([key, value]) => (
                  <div key={key} className="rounded-2xl bg-slate-50 px-3 py-3 text-sm">
                    <div className="text-xs uppercase tracking-[0.18em] text-slate-500">{key}</div>
                    <div className="mt-2 break-all font-medium text-slate-900">
                      {renderMetadataValue(value)}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs uppercase tracking-[0.3em] text-slate-500">摘要内容</div>
              <div className="mt-2 text-sm text-slate-600">
                默认先显示轻量纯文本。需要时再展开全文，不做 markdown 解析。
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {canExpandSummary ? (
                <button
                  type="button"
                  onClick={() => setShowFullSummary((current) => !current)}
                  className="inline-flex items-center justify-center rounded-full border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
                >
                  {showFullSummary ? '收起全文' : '展开全文'}
                </button>
              ) : null}
              <button
                type="button"
                onClick={() => {
                  void handleCopySummary()
                }}
                className="inline-flex items-center justify-center rounded-full border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
              >
                复制摘要
              </button>
            </div>
          </div>

          <div className="mt-5 rounded-[26px] border border-slate-200 bg-white px-5 py-5">
            {summaryText ? (
              <pre className="m-0 whitespace-pre-wrap break-words font-sans text-sm leading-7 text-slate-700">
                {displayedSummary}
              </pre>
            ) : (
              <div className="text-sm text-slate-600">这个节点还没有保存完整摘要。</div>
            )}
          </div>
        </article>
      </section>
    </div>
  )
}
