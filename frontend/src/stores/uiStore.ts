import { create } from 'zustand'

export type ToastTone = 'info' | 'success' | 'warning' | 'error'

export interface Toast {
  id: string
  title: string
  description?: string
  tone: ToastTone
}

interface UiState {
  toasts: Toast[]
  pushToast: (toast: Toast) => void
  dismissToast: (id: string) => void
  clearToasts: () => void
}

function makeToastId() {
  return typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
    ? crypto.randomUUID()
    : `toast-${Date.now()}`
}

export const useUiStore = create<UiState>()((set) => ({
  toasts: [],

  pushToast: (toast) =>
    set((state) => ({
      toasts: [...state.toasts.filter((item) => item.id !== toast.id), toast],
    })),

  dismissToast: (id) =>
    set((state) => ({
      toasts: state.toasts.filter((toast) => toast.id !== id),
    })),

  clearToasts: () => set({ toasts: [] }),
}))

export function pushGlobalToast(
  toast: Omit<Toast, 'id'> & {
    id?: string
  },
) {
  const nextToast = {
    ...toast,
    id: toast.id ?? makeToastId(),
  }
  useUiStore.getState().pushToast(nextToast)
  return nextToast.id
}
