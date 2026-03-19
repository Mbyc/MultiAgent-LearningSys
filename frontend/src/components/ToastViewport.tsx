import { useEffect } from 'react'

import { useUiStore } from '@/stores/uiStore'

const toneClasses = {
  info: 'border-sky-200 bg-sky-50 text-sky-900',
  success: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  warning: 'border-amber-200 bg-amber-50 text-amber-900',
  error: 'border-rose-200 bg-rose-50 text-rose-900',
} as const

export default function ToastViewport() {
  const toasts = useUiStore((state) => state.toasts)
  const dismissToast = useUiStore((state) => state.dismissToast)

  useEffect(() => {
    const timers = toasts.map((toast) =>
      window.setTimeout(() => {
        dismissToast(toast.id)
      }, 4200),
    )

    return () => {
      for (const timer of timers) {
        window.clearTimeout(timer)
      }
    }
  }, [dismissToast, toasts])

  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex justify-end px-4">
      <div className="flex w-full max-w-md flex-col gap-3">
        {toasts.map((toast) => (
          <article
            key={toast.id}
            className={`toast-card pointer-events-auto rounded-[24px] border px-4 py-4 shadow-lg ${toneClasses[toast.tone]}`}
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-sm font-semibold">{toast.title}</div>
                {toast.description ? (
                  <div className="mt-1 text-sm leading-6 opacity-80">{toast.description}</div>
                ) : null}
              </div>
              <button
                type="button"
                onClick={() => dismissToast(toast.id)}
                className="rounded-full bg-white/70 px-2 py-1 text-[11px] font-semibold uppercase tracking-[0.22em]"
              >
                关闭
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  )
}
