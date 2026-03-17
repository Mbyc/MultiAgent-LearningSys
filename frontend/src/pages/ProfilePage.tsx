import { useAuthStore } from '@/stores/authStore'

/** 用户设置页面 — 完整实现见 Phase 5 */
export default function ProfilePage() {
  const user = useAuthStore((s) => s.user)

  return (
    <div className="p-6">
      <h2 className="text-xl font-semibold text-gray-800 mb-6">个人设置</h2>

      <div className="bg-white rounded-xl border border-gray-200 p-5 max-w-md">
        <h3 className="font-medium text-gray-700 mb-4">账号信息</h3>
        {user ? (
          <div className="space-y-3">
            <div>
              <p className="text-xs text-gray-500">邮箱</p>
              <p className="text-sm text-gray-800">{user.email}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500">用户 ID</p>
              <p className="text-sm text-gray-800 font-mono">{user.id}</p>
            </div>
          </div>
        ) : (
          <p className="text-sm text-gray-400">用户信息加载中…</p>
        )}
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-5 max-w-md mt-4">
        <h3 className="font-medium text-gray-700 mb-2">语音输入设置</h3>
        <p className="text-xs text-gray-400">
          语音输入配置将在 Phase 5 (T5.2) 完整实现
        </p>
      </div>
    </div>
  )
}
