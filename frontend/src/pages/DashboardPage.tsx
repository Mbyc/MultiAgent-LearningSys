/** 学习概览仪表盘 — 完整实现见 Phase 5 */
export default function DashboardPage() {
  return (
    <div className="p-6">
      <h2 className="text-xl font-semibold text-gray-800 mb-6">学习概览</h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        {/* 统计卡片占位 */}
        {[
          { label: '已研究主题', value: '—', desc: 'Phase 5 完整实现' },
          { label: '知识节点数', value: '—', desc: 'Phase 5 完整实现' },
          { label: '平均掌握度', value: '—', desc: 'Phase 5 完整实现' },
        ].map((card) => (
          <div
            key={card.label}
            className="bg-white rounded-xl border border-gray-200 p-5"
          >
            <p className="text-sm text-gray-500">{card.label}</p>
            <p className="text-3xl font-bold text-gray-800 mt-1">{card.value}</p>
            <p className="text-xs text-gray-400 mt-1">{card.desc}</p>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h3 className="font-medium text-gray-700 mb-3">最近学习活动</h3>
        <p className="text-sm text-gray-400">暂无数据 — Phase 5 完整实现</p>
      </div>
    </div>
  )
}
