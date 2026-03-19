import { Link } from 'react-router-dom'

import MarkdownArticle from '@/components/MarkdownArticle'
import type { ResearchStatus } from '@/lib/api-types'

interface Props {
  topic: string | null
  report: string | null
  status: ResearchStatus | null
}

export default function ResearchResult({ topic, report, status }: Props) {
  return (
    <article className="glass-panel rounded-[28px] p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">报告</p>
          <h3 className="mt-2 text-xl font-semibold text-slate-950">
            {topic ? `${topic} 研究结果` : '最终输出'}
          </h3>
        </div>
        <Link to="/app/knowledge" className="text-sm font-medium text-slate-700 underline">
          查看图谱
        </Link>
      </div>

      {report ? (
        <article className="markdown-card mt-5 max-h-[720px] overflow-auto rounded-[26px] bg-white px-5 py-5 text-sm leading-7 text-slate-700">
          <MarkdownArticle markdown={report} />
        </article>
      ) : (
        <div className="mt-5 rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
          {status === 'failed' ? '会话在生成报告前失败了。' : '后端会话完成后，报告会显示在这里。'}
        </div>
      )}
    </article>
  )
}
