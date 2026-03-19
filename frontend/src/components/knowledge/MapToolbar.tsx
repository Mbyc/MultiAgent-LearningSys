import { formatLayoutMode } from '@/lib/ui-text'
import type { LayoutMode } from '@/components/knowledge/flowLayout'

interface Props {
  layoutMode: LayoutMode
  resolvedLayout: Exclude<LayoutMode, 'auto'> | null
  isFullscreen: boolean
  onLayoutChange: (layoutMode: LayoutMode) => void
  onResetViewport: () => void
  onToggleFullscreen: () => void
}

export default function MapToolbar({
  layoutMode,
  resolvedLayout,
  isFullscreen,
  onLayoutChange,
  onResetViewport,
  onToggleFullscreen,
}: Props) {
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3 px-1">
      <div>
        <p className="text-xs uppercase tracking-[0.3em] text-slate-500">可视化图谱</p>
        <h3 className="mt-2 text-xl font-semibold text-slate-950">
          布局：{formatLayoutMode(resolvedLayout ?? layoutMode)}
        </h3>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <div className="inline-flex rounded-full bg-slate-100 p-1">
          {(['auto', 'backend', 'dagre', 'elk'] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => onLayoutChange(mode)}
              className={[
                'rounded-full px-4 py-2 text-xs font-medium uppercase tracking-[0.22em] transition',
                layoutMode === mode
                  ? 'bg-slate-950 text-white'
                  : 'text-slate-600 hover:text-slate-900',
              ].join(' ')}
            >
              {formatLayoutMode(mode)}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={onResetViewport}
          className="rounded-full bg-white px-4 py-2 text-xs font-medium uppercase tracking-[0.18em] text-slate-700 shadow-sm transition hover:bg-slate-50"
        >
          重置视图
        </button>
        <button
          type="button"
          onClick={onToggleFullscreen}
          className="rounded-full bg-white px-4 py-2 text-xs font-medium uppercase tracking-[0.18em] text-slate-700 shadow-sm transition hover:bg-slate-50"
        >
          {isFullscreen ? '退出全屏' : '全屏'}
        </button>
      </div>
    </div>
  )
}
