/**
 * 知识导图页面
 *
 * 完整实现见 Phase 5 (T5.3)：
 *   - @xyflow/react 画布
 *   - Dagre / ELK 布局引擎
 *   - KnowledgeNode：BKT 热力色节点
 *   - NodeSidebar：节点详情抽屉
 */
export default function KnowledgeMapPage() {
  return (
    <div className="p-6 flex flex-col h-full">
      <h2 className="text-xl font-semibold text-gray-800 mb-4">知识导图</h2>

      {/* 画布占位 */}
      <div className="flex-1 bg-white rounded-xl border border-gray-200 flex items-center justify-center">
        <div className="text-center text-gray-400">
          <p className="text-5xl mb-3">🗺️</p>
          <p className="text-sm">知识导图将在 Phase 5 (T5.3) 完整实现</p>
          <p className="text-xs mt-1">
            基于 @xyflow/react，支持 Dagre / ELK 布局，BKT 掌握度热力色标注
          </p>
        </div>
      </div>
    </div>
  )
}
