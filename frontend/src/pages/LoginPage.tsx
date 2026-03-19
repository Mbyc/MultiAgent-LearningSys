import { FormEvent, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { useAuthStore } from '@/stores/authStore'

type AuthMode = 'login' | 'register'

export default function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const login = useAuthStore((state) => state.login)
  const register = useAuthStore((state) => state.register)
  const isAuthenticated = useAuthStore(
    (state) => Boolean(state.accessToken && state.refreshToken),
  )

  const [mode, setMode] = useState<AuthMode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  if (isAuthenticated) {
    return <Navigate to="/app/dashboard" replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setIsSubmitting(true)

    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register(email, password)
      }

      const nextPath =
        (location.state as { from?: string } | null)?.from ?? '/app/dashboard'
      navigate(nextPath, { replace: true })
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : '认证失败。')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="login-layout min-h-screen px-4 py-10">
      <div className="mx-auto grid max-w-6xl gap-6 lg:grid-cols-[1.15fr_0.85fr]">
        <section className="glass-panel rounded-[32px] p-8 md:p-12">
          <p className="text-xs uppercase tracking-[0.35em] text-slate-500">AI 学习系统</p>
          <h1 className="mt-4 max-w-xl text-4xl font-semibold leading-tight text-slate-950 md:text-5xl">
            把研究、讲解与掌握度追踪整合进同一条学习工作流。
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-7 text-slate-600">
            后端能力已经接通。现在前端把登录、研究会话、费曼练习和知识图谱放进同一个运行时。
          </p>

          <div className="mt-10 grid gap-4 md:grid-cols-3">
            {[
              {
                title: '研究智能体',
                body: '发起一个主题研究，并实时查看会话进度更新。',
              },
              {
                title: '费曼练习',
                body: '用自己的话解释概念，并在每一轮拿到导师反馈。',
              },
              {
                title: '知识图谱',
                body: '查看节点掌握度、知识摘要和复习队列。',
              },
            ].map((item) => (
              <article key={item.title} className="rounded-3xl bg-white/70 p-5 shadow-sm">
                <h2 className="text-lg font-semibold text-slate-900">{item.title}</h2>
                <p className="mt-3 text-sm leading-6 text-slate-600">{item.body}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="glass-panel rounded-[32px] p-8 md:p-10">
          <div className="inline-flex rounded-full bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setMode('login')}
              className={[
                'rounded-full px-4 py-2 text-sm font-medium transition',
                mode === 'login'
                  ? 'bg-slate-950 text-white'
                  : 'text-slate-600 hover:text-slate-900',
              ].join(' ')}
            >
              登录
            </button>
            <button
              type="button"
              onClick={() => setMode('register')}
              className={[
                'rounded-full px-4 py-2 text-sm font-medium transition',
                mode === 'register'
                  ? 'bg-slate-950 text-white'
                  : 'text-slate-600 hover:text-slate-900',
              ].join(' ')}
            >
              注册账号
            </button>
          </div>

          <div className="mt-8">
            <h2 className="text-2xl font-semibold text-slate-950">
              {mode === 'login' ? '欢迎回来' : '创建你的学习空间'}
            </h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              {mode === 'login'
                ? '使用你在后端已经注册的账号登录。'
                : '注册后会立即签发访问令牌和刷新令牌。'}
            </p>
          </div>

          <form className="mt-8 space-y-5" onSubmit={(event) => void handleSubmit(event)}>
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-slate-700">邮箱</span>
              <input
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
                autoComplete="email"
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-slate-950"
                placeholder="learner@example.com"
              />
            </label>

            <label className="block">
              <span className="mb-2 block text-sm font-medium text-slate-700">密码</span>
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
                minLength={6}
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-slate-950"
                placeholder="至少 6 个字符"
              />
            </label>

            {error ? (
              <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                {error}
              </div>
            ) : null}

            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex w-full items-center justify-center rounded-2xl bg-slate-950 px-4 py-3 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? '提交中...' : mode === 'login' ? '登录' : '注册账号'}
            </button>
          </form>
        </section>
      </div>
    </div>
  )
}
