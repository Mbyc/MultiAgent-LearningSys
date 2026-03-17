import { useAuthStore } from '@/stores/authStore'

export default function ProfilePage() {
  const user = useAuthStore((state) => state.user)
  const hasAccessToken = useAuthStore((state) => Boolean(state.accessToken))
  const hasRefreshToken = useAuthStore((state) => Boolean(state.refreshToken))

  return (
    <div className="grid gap-4 xl:grid-cols-[0.9fr_1.1fr]">
      <article className="glass-panel rounded-[28px] p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Identity</p>
        <h3 className="mt-2 text-2xl font-semibold text-slate-950">Account snapshot</h3>

        <dl className="mt-6 space-y-4">
          {[
            { label: 'User ID', value: user?.id ?? 'Unavailable' },
            { label: 'Email', value: user?.email ?? 'Unavailable' },
            { label: 'Access token', value: hasAccessToken ? 'Present' : 'Missing' },
            { label: 'Refresh token', value: hasRefreshToken ? 'Present' : 'Missing' },
          ].map((item) => (
            <div key={item.label} className="rounded-3xl bg-white/70 px-4 py-4">
              <dt className="text-xs uppercase tracking-[0.22em] text-slate-500">{item.label}</dt>
              <dd className="mt-2 break-all text-sm font-medium text-slate-900">{item.value}</dd>
            </div>
          ))}
        </dl>
      </article>

      <article className="glass-panel rounded-[28px] p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Environment</p>
        <h3 className="mt-2 text-2xl font-semibold text-slate-950">Client runtime details</h3>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {[
            { label: 'Origin', value: window.location.origin },
            { label: 'Pathname', value: window.location.pathname },
            { label: 'User agent', value: navigator.userAgent },
            { label: 'Language', value: navigator.language },
          ].map((item) => (
            <div key={item.label} className="rounded-3xl bg-white/70 px-4 py-4">
              <div className="text-xs uppercase tracking-[0.22em] text-slate-500">{item.label}</div>
              <div className="mt-2 break-all text-sm leading-6 text-slate-700">{item.value}</div>
            </div>
          ))}
        </div>

        <div className="mt-6 rounded-3xl bg-slate-950 px-5 py-5 text-sm leading-7 text-slate-100">
          This page is intentionally operational. It helps verify that auth persistence, route
          protection, and the browser runtime are behaving correctly during integration checks.
        </div>
      </article>
    </div>
  )
}
