/**
 * 费曼对话页面
 *
 * 完整实现见 Phase 5 (T5.2)：
 *   - VoiceInput：分层语音输入
 *   - ChatBubbles：三方对话气泡（user/student_agent/teacher_agent）
 *   - SessionControls：结束/保存会话
 */
export default function FeynmanPage() {
  return (
    <div className="p-6 flex flex-col h-full">
      <h2 className="text-xl font-semibold text-gray-800 mb-6">费曼对话</h2>

      {/* 对话区域占位 */}
      <div className="flex-1 bg-white rounded-xl border border-gray-200 p-5 flex items-center justify-center">
        <div className="text-center text-gray-400">
          <p className="text-4xl mb-3">💬</p>
          <p className="text-sm">费曼对话界面将在 Phase 5 (T5.2) 完整实现</p>
          <p className="text-xs mt-1">
            包含语音输入、三方对话气泡（小学生 Agent / 老师 Agent / 用户）
          </p>
        </div>
      </div>
    </div>
  )
}
