import type { ReactNode } from 'react'

interface Props {
  draft: string
  isBusy: boolean
  disabled: boolean
  onDraftChange: (value: string) => void
  onSend: () => void
  onEnd: () => void
  onReset: () => void
  voiceInput: ReactNode
}

export default function SessionControls({
  draft,
  isBusy,
  disabled,
  onDraftChange,
  onSend,
  onEnd,
  onReset,
  voiceInput,
}: Props) {
  return (
    <div className="mt-5 border-t border-white/40 pt-4">
      <textarea
        value={draft}
        onChange={(event) => onDraftChange(event.target.value)}
        rows={4}
        disabled={disabled}
        placeholder="直接回答上面的提问，尽量说清楚概念、过程和例子..."
        className="w-full rounded-[24px] border border-slate-200 bg-white px-4 py-3 text-sm leading-6 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-slate-950 disabled:cursor-not-allowed disabled:opacity-60"
      />

      <div className="mt-4">{voiceInput}</div>

      <div className="mt-4 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={onSend}
          disabled={disabled || isBusy || !draft.trim()}
          className="rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
        >
          发送回答
        </button>

        <button
          type="button"
          onClick={onEnd}
          disabled={disabled || isBusy}
          className="rounded-full bg-rose-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-rose-500 disabled:cursor-not-allowed disabled:opacity-60"
        >
          结束会话
        </button>

        <button
          type="button"
          onClick={onReset}
          className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
        >
          清空本地状态
        </button>
      </div>
    </div>
  )
}
