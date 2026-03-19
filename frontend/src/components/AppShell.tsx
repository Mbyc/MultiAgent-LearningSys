import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'

import { useAuthStore } from '@/stores/authStore'

const navItems = [
  { to: '/app/dashboard', label: '总览', description: '进度与复习队列' },
  { to: '/app/research', label: '研究', description: '发起主题研究' },
  { to: '/app/feynman', label: '费曼', description: '进行讲解练习' },
  { to: '/app/knowledge', label: '知识图谱', description: '查看节点与掌握度' },
  { to: '/app/settings', label: '设置', description: '模型与运行参数' },
  { to: '/app/profile', label: '个人信息', description: '账号与环境信息' },
]

const pageTitles: Record<string, string> = {
  '/app/dashboard': '学习驾驶舱',
  '/app/research': '研究工作流',
  '/app/feynman': '费曼导师',
  '/app/knowledge': '知识图谱',
  '/app/settings': '模型设置',
  '/app/profile': '个人信息',
}

export default function AppShell() {
  const location = useLocation()
  const navigate = useNavigate()
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)

  const currentTitle =
    Object.entries(pageTitles).find(([path]) => location.pathname.startsWith(path))?.[1] ??
    '学习驾驶舱'

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="min-h-screen">
      <div className="mx-auto flex min-h-screen max-w-[1600px] gap-4 px-4 py-4 md:px-6">
        <aside className="glass-panel hidden w-80 shrink-0 flex-col rounded-[28px] p-5 md:flex">
          <div className="border-b border-white/40 pb-5">
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">学习记录</p>
            <h1 className="mt-3 text-2xl font-semibold text-slate-900">多智能体学习台</h1>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              研究主题，检验解释质量，并在图谱上观察掌握度变化。
            </p>
          </div>

          <nav className="mt-6 flex flex-1 flex-col gap-2">
            {navItems.map((item) => (
              <NavLink key={item.to} to={item.to}>
                {({ isActive }) => (
                  <div
                    className={[
                      'rounded-2xl border px-4 py-3 transition',
                      isActive
                        ? 'border-slate-900 bg-slate-950 shadow-lg shadow-slate-900/15'
                        : 'border-transparent bg-white/55 hover:border-slate-200 hover:bg-white',
                    ].join(' ')}
                  >
                    <div
                      className={[
                        'text-sm font-semibold',
                        isActive ? 'text-white' : 'text-slate-900',
                      ].join(' ')}
                    >
                      {item.label}
                    </div>
                    <div
                      className={[
                        'mt-1 text-xs leading-5',
                        isActive ? 'text-slate-200' : 'text-slate-500',
                      ].join(' ')}
                    >
                      {item.description}
                    </div>
                  </div>
                )}
              </NavLink>
            ))}
          </nav>

          <div className="rounded-2xl bg-slate-950 px-4 py-4 text-slate-50">
            <p className="text-xs uppercase tracking-[0.25em] text-slate-300">已登录</p>
            <p className="mt-2 truncate text-sm font-medium">{user?.email ?? '未知用户'}</p>
            <button
              type="button"
              onClick={() => {
                void handleLogout()
              }}
              className="mt-4 inline-flex items-center rounded-full border border-white/20 px-3 py-1.5 text-xs font-medium text-white transition hover:border-white/50 hover:bg-white/10"
            >
              退出登录
            </button>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col gap-4">
          <header className="glass-panel rounded-[28px] px-5 py-4">
            <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.3em] text-slate-500">工作台</p>
                <h2 className="mt-2 text-2xl font-semibold text-slate-950">{currentTitle}</h2>
              </div>
              <div className="flex flex-wrap gap-2 md:hidden">
                {navItems.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      [
                        'rounded-full px-3 py-1.5 text-xs font-medium transition',
                        isActive
                          ? 'bg-slate-950 text-white'
                          : 'bg-white/70 text-slate-700 hover:bg-white',
                      ].join(' ')
                    }
                  >
                    {item.label}
                  </NavLink>
                ))}
              </div>
            </div>
          </header>

          <main className="min-h-0 flex-1">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  )
}
