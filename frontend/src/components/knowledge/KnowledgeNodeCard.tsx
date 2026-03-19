import { Handle, Position, type NodeProps } from '@xyflow/react'

import { formatKnowledgeLevel } from '@/lib/ui-text'
import type { KnowledgeNode } from '@/stores/knowledgeStore'

function palette(node: KnowledgeNode) {
  if (node.needsReview) {
    return {
      background: '#fff1f2',
      border: '#fb7185',
      text: '#9f1239',
      badge: '#ffe4e6',
    }
  }

  if (node.mastery >= 0.75) {
    return {
      background: '#ecfdf5',
      border: '#34d399',
      text: '#065f46',
      badge: '#d1fae5',
    }
  }

  return {
    background: '#fffbeb',
    border: '#f59e0b',
    text: '#92400e',
    badge: '#fef3c7',
  }
}

export default function KnowledgeNodeCard({ data }: NodeProps) {
  const nodeData = data as {
    node: KnowledgeNode
    isSelected: boolean
  }
  const node = nodeData.node
  const colors = palette(node)

  return (
    <div
      className="relative rounded-[24px] px-4 py-4"
      style={{
        background: colors.background,
        color: colors.text,
        border: `2px solid ${colors.border}`,
        boxShadow: nodeData.isSelected
          ? '0 18px 42px rgba(15, 23, 42, 0.22)'
          : '0 12px 24px rgba(148, 163, 184, 0.18)',
      }}
    >
      {node.needsReview ? (
        <div className="absolute -right-2 -top-2 flex h-7 w-7 items-center justify-center rounded-full border-2 border-white bg-rose-500 text-xs font-bold text-white shadow-lg">
          !
        </div>
      ) : null}

      <Handle type="target" position={Position.Left} className="!h-3 !w-3 !border-0 !bg-slate-400" />
      <Handle type="source" position={Position.Right} className="!h-3 !w-3 !border-0 !bg-slate-400" />

      <div className="flex items-start justify-between gap-3">
        <div className="text-sm font-semibold">{node.title}</div>
        <span
          className="rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.18em]"
          style={{ background: colors.badge }}
        >
          {formatKnowledgeLevel(node.level)}
        </span>
      </div>

      <div className="mt-3 text-xs opacity-80">掌握度 {(node.mastery * 100).toFixed(0)}%</div>
      {node.needsReview ? (
        <div className="mt-2 text-[11px] font-semibold uppercase tracking-[0.18em]">需要复习</div>
      ) : null}
    </div>
  )
}
