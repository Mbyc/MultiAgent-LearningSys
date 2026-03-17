import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'

import { useAuthStore } from '@/stores/authStore'

const navItems = [
  { to: '/app/dashboard', label: 'Overview', description: 'Progress and review queue' },
  { to: '/app/research', label: 'Research', description: 'Run guided topic analysis' },
  { to: '/app/feynman', label: 'Feynman', description: 'Practice with the tutor loop' },
  { to: '/app/knowledge', label: 'Knowledge Map', description: 'Inspect nodes and mastery' },
  { to: '/app/profile', label: 'Profile', description: 'Account and environment info' },
]

const pageTitles: Record<string, string> = {
  '/app/dashboard': 'Learning cockpit',
  '/app/research': 'Research workflow',
  '/app/feynman': 'Feynman tutor',
  '/app/knowledge': 'Knowledge map',
  '/app/profile': 'Profile',
}

export default function AppShell() {
  const location = useLocation()
  const navigate = useNavigate()
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)

  const currentTitle =
    Object.entries(pageTitles).find(([path]) => location.pathname.startsWith(path))?.[1] ??
    'Learning cockpit'

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="min-h-screen">
      <div className="mx-auto flex min-h-screen max-w-[1600px] gap-4 px-4 py-4 md:px-6">
        <aside className="glass-panel hidden w-80 shrink-0 flex-col rounded-[28px] p-5 md:flex">
          <div className="border-b border-white/40 pb-5">
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Study Record</p>
            <h1 className="mt-3 text-2xl font-semibold text-slate-900">
              Multi-agent learning console
            </h1>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Research a topic, pressure-test your explanation, and watch mastery move on the map.
            </p>
          </div>

          <nav className="mt-6 flex flex-1 flex-col gap-2">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  [
                    'rounded-2xl border px-4 py-3 transition',
                    isActive
                      ? 'border-slate-900 bg-slate-950 text-white shadow-lg shadow-slate-900/15'
                      : 'border-transparent bg-white/55 text-slate-700 hover:border-slate-200 hover:bg-white',
                  ].join(' ')
                }
              >
                <div className="text-sm font-semibold">{item.label}</div>
                <div className="mt-1 text-xs leading-5 opacity-70">{item.description}</div>
              </NavLink>
            ))}
          </nav>

          <div className="rounded-2xl bg-slate-950 px-4 py-4 text-slate-50">
            <p className="text-xs uppercase tracking-[0.25em] text-slate-300">Signed in</p>
            <p className="mt-2 truncate text-sm font-medium">{user?.email ?? 'Unknown user'}</p>
            <button
              type="button"
              onClick={() => {
                void handleLogout()
              }}
              className="mt-4 inline-flex items-center rounded-full border border-white/20 px-3 py-1.5 text-xs font-medium text-white transition hover:border-white/50 hover:bg-white/10"
            >
              Log out
            </button>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col gap-4">
          <header className="glass-panel rounded-[28px] px-5 py-4">
            <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Workspace</p>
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
