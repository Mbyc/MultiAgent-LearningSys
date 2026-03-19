import type { BKTState } from '@/stores/knowledgeStore'

const metrics = [
  { key: 'pLt', label: 'P(Lt)' },
  { key: 'pL0', label: 'P(L0)' },
  { key: 'pT', label: 'P(T)' },
  { key: 'pG', label: 'P(G)' },
  { key: 'pS', label: 'P(S)' },
] as const

function pointFor(index: number, value: number, radius: number) {
  const angle = (-Math.PI / 2) + (index / metrics.length) * Math.PI * 2
  const scaledRadius = radius * value

  return {
    x: 90 + Math.cos(angle) * scaledRadius,
    y: 90 + Math.sin(angle) * scaledRadius,
  }
}

export default function BKTRadarChart({ state }: { state: BKTState | null }) {
  if (!state) {
    return (
      <div className="rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
        该节点还没有 BKT 状态记录。
      </div>
    )
  }

  const values = metrics.map((metric) => state[metric.key])
  const polygonPoints = values
    .map((value, index) => {
      const point = pointFor(index, value, 58)
      return `${point.x},${point.y}`
    })
    .join(' ')

  return (
    <div className="rounded-3xl bg-white/70 px-4 py-4">
      <div className="text-xs uppercase tracking-[0.22em] text-slate-500">BKT 雷达图</div>
      <svg viewBox="0 0 180 180" className="mt-4 w-full max-w-[280px]">
        {[0.25, 0.5, 0.75, 1].map((ring) => {
          const ringPoints = metrics
            .map((_, index) => {
              const point = pointFor(index, ring, 58)
              return `${point.x},${point.y}`
            })
            .join(' ')

          return (
            <polygon
              key={ring}
              points={ringPoints}
              fill="none"
              stroke="rgba(148, 163, 184, 0.4)"
              strokeWidth="1"
            />
          )
        })}

        {metrics.map((metric, index) => {
          const outerPoint = pointFor(index, 1, 58)
          const labelPoint = pointFor(index, 1.18, 58)

          return (
            <g key={metric.key}>
              <line
                x1="90"
                y1="90"
                x2={outerPoint.x}
                y2={outerPoint.y}
                stroke="rgba(148, 163, 184, 0.4)"
                strokeWidth="1"
              />
              <text
                x={labelPoint.x}
                y={labelPoint.y}
                textAnchor="middle"
                fontSize="10"
                fill="#475569"
              >
                {metric.label}
              </text>
            </g>
          )
        })}

        <polygon points={polygonPoints} fill="rgba(15, 23, 42, 0.16)" stroke="#0f172a" strokeWidth="2" />
      </svg>
    </div>
  )
}
