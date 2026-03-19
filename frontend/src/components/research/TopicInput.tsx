import type { FormEvent } from 'react'

interface Props {
  topic: string
  isSubmitting: boolean
  onTopicChange: (value: string) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}

export default function TopicInput({ topic, isSubmitting, onTopicChange, onSubmit }: Props) {
  return (
    <article className="glass-panel rounded-[28px] p-6">
      <p className="text-xs uppercase tracking-[0.3em] text-slate-500">发起研究</p>
      <h3 className="mt-2 text-2xl font-semibold text-slate-950">开始一次研究</h3>
      <p className="mt-3 text-sm leading-6 text-slate-600">
        提交一个主题，让研究智能体跑完整个后端工作流，并生成报告与知识图谱。
      </p>

      <form className="mt-6 space-y-4" onSubmit={onSubmit}>
        <textarea
          value={topic}
          onChange={(event) => onTopicChange(event.target.value)}
          rows={4}
          placeholder="例如：贝叶斯知识追踪基础"
          className="w-full rounded-[24px] border border-slate-200 bg-white px-4 py-3 text-sm leading-6 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-slate-950"
        />
        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex items-center rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting ? '提交中...' : '开始研究'}
        </button>
      </form>
    </article>
  )
}
