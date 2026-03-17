/**
 * 深度研究页面
 *
 * 完整实现见 Phase 5 (T5.1)：
 *   - TopicInput：主题输入框
 *   - ResearchProgress：WebSocket 实时进度
 *   - ResearchResult：Markdown 报告渲染
 */
export default function ResearchPage() {
  return (
    <div className="p-6">
      <h2 className="text-xl font-semibold text-gray-800 mb-6">深度研究</h2>

      {/* TopicInput 占位 */}
      <div className="bg-white rounded-xl border border-gray-200 p-5 mb-4">
        <p className="text-sm font-medium text-gray-700 mb-2">输入研究主题</p>
        <div className="flex gap-2">
          <input
            disabled
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm bg-gray-50"
            placeholder="例如：量子计算基础、机器学习原理… (Phase 5 实现)"
          />
          <button
            disabled
            className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm opacity-50 cursor-not-allowed"
          >
            开始研究
          </button>
        </div>
      </div>

      {/* Progress 占位 */}
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <p className="text-sm text-gray-400">
          研究进度与报告将在 Phase 5 (T5.1) 完整实现
        </p>
      </div>
    </div>
  )
}
