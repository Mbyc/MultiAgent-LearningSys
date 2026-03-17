import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/stores/authStore'

const navItems = [
  { to: '/app/dashboard', label: '学习概览', icon: '📊' },
  { to: '/app/research',  label: '深度研究', icon: '🔬' },
  { to: '/app/feynman',   label: '费曼对话', icon: '💬' },
  { to: '/app/knowledge', label: '知识导图', icon: '🗺️' },
  { to: '/app/profile',   label: '个人设置', icon: '⚙️' },
]

/** 全局布局：左侧导航 + 主内容区 */
export default function AppShell() {
  const logout = useAuthStore((s) => s.logout)
  const user   = useAuthStore((s) => s.user)
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="flex h-screen bg-gray-50">
      {/* 左侧导航栏 */}
      <aside className="w-56 bg-white border-r border-gray-200 flex flex-col">
        {/* Logo */}
        <div className="px-4 py-5 border-b border-gray-200">
          <h1 className="text-sm font-semibold text-gray-800 leading-tight">
            模块化多智能体<br />辅助学习系统
          </h1>
        </div>

        {/* 导航菜单 */}
        <nav className="flex-1 px-2 py-4 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive
                    ? 'bg-blue-50 text-blue-700 font-medium'
                    : 'text-gray-600 hover:bg-gray-100'
                }`
              }
            >
              <span>{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        {/* 用户信息 + 登出 */}
        <div className="px-4 py-4 border-t border-gray-200">
          {user && (
            <p className="text-xs text-gray-500 truncate mb-2">{user.email}</p>
          )}
          <button
            onClick={handleLogout}
            className="w-full text-left text-xs text-gray-500 hover:text-red-600 transition-colors"
          >
            退出登录
          </button>
        </div>
      </aside>

      {/* 主内容区 */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
