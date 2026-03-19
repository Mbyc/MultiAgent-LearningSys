import { Component, type ErrorInfo, type ReactNode } from 'react'

import { queryClient } from '@/lib/query-client'
import { pushGlobalToast } from '@/stores/uiStore'

interface Props {
  children: ReactNode
}

interface State {
  error: Error | null
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = {
    error: null,
  }

  static getDerivedStateFromError(error: Error) {
    return { error }
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    pushGlobalToast({
      tone: 'error',
      title: '界面崩溃',
      description: error.message,
    })

    if (import.meta.env.DEV) {
      console.error(error, errorInfo)
    }
  }

  handleRetry = () => {
    queryClient.invalidateQueries().catch(() => undefined)
    this.setState({ error: null })
  }

  render() {
    if (this.state.error) {
      return (
        <div className="flex min-h-screen items-center justify-center px-4 py-10">
          <article className="glass-panel max-w-xl rounded-[32px] p-8">
            <p className="text-xs uppercase tracking-[0.35em] text-slate-500">错误边界</p>
            <h1 className="mt-4 text-3xl font-semibold text-slate-950">
              工作台出现了无法恢复的渲染错误。
            </h1>
            <p className="mt-4 text-sm leading-7 text-slate-600">
              {this.state.error.message || '发生了意外的界面错误。'}
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={this.handleRetry}
                className="rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800"
              >
                重试渲染
              </button>
              <button
                type="button"
                onClick={() => window.location.reload()}
                className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
              >
                重新加载
              </button>
            </div>
          </article>
        </div>
      )
    }

    return this.props.children
  }
}
