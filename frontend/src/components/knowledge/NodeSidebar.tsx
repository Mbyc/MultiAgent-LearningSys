import { Link } from 'react-router-dom'

import BKTRadarChart from '@/components/knowledge/BKTRadarChart'
import { formatKnowledgeLevel } from '@/lib/ui-text'
import type { KnowledgeNodeDetail } from '@/stores/knowledgeStore'

export interface RelatedKnowledgeItem {
  id: string
  title: string
  relation: string
}

interface Props {
  detail: KnowledgeNodeDetail | null
  relatedNodes: RelatedKnowledgeItem[]
  onSelectRelatedNode: (nodeId: string) => void
  onDeleteNode: () => void
  isDeleting: boolean
}

const SUMMARY_PREVIEW_LIMIT = 280

function stripMarkdown(text: string) {
  return text
    .replace(/```[\s\S]*?```/g, '')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '$1')
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/^>\s?/gm, '')
    .replace(/^[-*]\s+/gm, '')
    .replace(/^\d+\.\s+/gm, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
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

export default function NodeSidebar({
  detail,
  relatedNodes,
  onSelectRelatedNode,
  onDeleteNode,
  isDeleting,
}: Props) {
  if (!detail) {
    return (
      <article className="glass-panel rounded-[28px] p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-500">节点详情</p>
        <div className="mt-5 rounded-3xl bg-white/70 px-4 py-5 text-sm leading-7 text-slate-600">
          点击一个知识节点后，这里只展示少量预览信息。完整摘要会在独立详情页中打开。
        </div>
      </article>
    )
  }

  const plainSummary = detail.summary ? stripMarkdown(detail.summary) : ''
  const summaryPreview =
    plainSummary.length > SUMMARY_PREVIEW_LIMIT
      ? `${plainSummary.slice(0, SUMMARY_PREVIEW_LIMIT).trimEnd()}...`
      : plainSummary

  return (
    <article className="glass-panel rounded-[28px] p-6">
      <p className="text-xs uppercase tracking-[0.3em] text-slate-500">节点详情</p>
      <h3 className="mt-2 text-xl font-semibold text-slate-950">{detail.node.title}</h3>

      <div className="mt-4 rounded-3xl border border-sky-100 bg-sky-50 px-4 py-4 text-sm leading-7 text-sky-900">
        图谱页只保留轻量预览，避免点击节点时拖慢整张图。完整摘要已移到单独详情页。
      </div>

      <div className="mt-4 rounded-3xl bg-white/70 px-4 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-xs uppercase tracking-[0.22em] text-slate-500">摘要预览</div>
            <div className="mt-1 text-sm text-slate-600">这里只看关键信息，深入阅读请进入详情页。</div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to={`/app/feynman/${detail.node.id}`}
              className="inline-flex items-center justify-center rounded-full bg-sky-600 px-4 py-2 text-sm font-semibold text-white shadow-[0_10px_24px_rgba(2,132,199,0.28)] transition hover:bg-sky-500"
            >
              围绕这个节点练习
            </Link>
            <Link
              to={`/app/knowledge/${detail.node.id}`}
              className="inline-flex items-center justify-center rounded-full border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              打开详情页
            </Link>
            <button
              type="button"
              onClick={onDeleteNode}
              disabled={isDeleting}
              className="inline-flex items-center justify-center rounded-full bg-rose-600 px-4 py-2 text-sm font-semibold text-white shadow-[0_10px_24px_rgba(225,29,72,0.22)] transition hover:bg-rose-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isDeleting ? '删除中...' : '删除这个节点'}
            </button>
          </div>
        </div>

        <div className="mt-4 rounded-2xl bg-slate-50 px-4 py-4 text-sm leading-7 text-slate-700">
          {summaryPreview || '这个节点还没有保存摘要。'}
        </div>
      </div>

      <div className="mt-4 rounded-3xl bg-white/70 px-4 py-4">
        <div className="text-xs uppercase tracking-[0.22em] text-slate-500">相关知识</div>
        <div className="mt-3 grid gap-3">
          {relatedNodes.length === 0 ? (
            <div className="rounded-2xl bg-slate-50 px-3 py-3 text-sm text-slate-600">
              当前节点没有直接关联项。
            </div>
          ) : (
            relatedNodes.map((node) => (
              <button
                key={`${node.relation}-${node.id}`}
                type="button"
                onClick={() => onSelectRelatedNode(node.id)}
                className="rounded-2xl bg-slate-50 px-3 py-3 text-left transition hover:bg-slate-100"
              >
                <div className="text-xs uppercase tracking-[0.18em] text-slate-500">{node.relation}</div>
                <div className="mt-2 text-sm font-semibold text-slate-900">{node.title}</div>
              </button>
            ))
          )}
        </div>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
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
  )
}
