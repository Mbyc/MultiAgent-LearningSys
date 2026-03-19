import { useAuthStore } from '@/stores/authStore'

export default function ProfilePage() {
  const user = useAuthStore((state) => state.user)
  const hasAccessToken = useAuthStore((state) => Boolean(state.accessToken))
  const hasRefreshToken = useAuthStore((state) => Boolean(state.refreshToken))

  return (
    <div className="grid gap-4 xl:grid-cols-[0.9fr_1.1fr]">
      <article className="glass-panel rounded-[28px] p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-500">身份信息</p>
        <h3 className="mt-2 text-2xl font-semibold text-slate-950">账号快照</h3>

        <dl className="mt-6 space-y-4">
          {[
            { label: '用户 ID', value: user?.id ?? '不可用' },
            { label: '邮箱', value: user?.email ?? '不可用' },
            { label: '访问令牌', value: hasAccessToken ? '已存在' : '缺失' },
            { label: '刷新令牌', value: hasRefreshToken ? '已存在' : '缺失' },
          ].map((item) => (
            <div key={item.label} className="rounded-3xl bg-white/70 px-4 py-4">
              <dt className="text-xs uppercase tracking-[0.22em] text-slate-500">{item.label}</dt>
              <dd className="mt-2 break-all text-sm font-medium text-slate-900">{item.value}</dd>
            </div>
          ))}
        </dl>
      </article>

      <article className="glass-panel rounded-[28px] p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-500">环境信息</p>
        <h3 className="mt-2 text-2xl font-semibold text-slate-950">客户端运行时详情</h3>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {[
            { label: '来源域名', value: window.location.origin },
            { label: '当前路径', value: window.location.pathname },
            { label: '用户代理', value: navigator.userAgent },
            { label: '语言', value: navigator.language },
          ].map((item) => (
            <div key={item.label} className="rounded-3xl bg-white/70 px-4 py-4">
              <div className="text-xs uppercase tracking-[0.22em] text-slate-500">{item.label}</div>
              <div className="mt-2 break-all text-sm leading-6 text-slate-700">{item.value}</div>
            </div>
          ))}
        </div>

        <div className="mt-6 rounded-3xl bg-slate-950 px-5 py-5 text-sm leading-7 text-slate-100">
          这个页面主要用于联调核验，方便确认鉴权持久化、路由保护以及浏览器运行时是否正常。
        </div>
      </article>
    </div>
  )
}
