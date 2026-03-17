/**
 * WebSocket 连接 Hook
 *
 * 订阅 /ws/{sessionId} 端点，接收服务端推送的进度事件。
 * 完整实现见 Phase 4 (T4.3)
 */

import { useCallback, useEffect, useRef } from 'react'

interface Options {
  onMessage: (data: unknown) => void
  onOpen?: () => void
  onClose?: () => void
  autoReconnect?: boolean
  reconnectInterval?: number
}

export function useWebSocket(sessionId: string | null, options: Options) {
  const wsRef        = useRef<WebSocket | null>(null)
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const { onMessage, onOpen, onClose, autoReconnect = true, reconnectInterval = 3000 } = options

  const connect = useCallback(() => {
    if (!sessionId) return

    const wsUrl = `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}/ws/${sessionId}`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => {
      onOpen?.()
    }

    ws.onmessage = (event: MessageEvent<string>) => {
      try {
        const data: unknown = JSON.parse(event.data)
        onMessage(data)
      } catch {
        onMessage(event.data)
      }
    }

    ws.onclose = () => {
      onClose?.()
      // 自动重连
      if (autoReconnect && sessionId) {
        reconnectRef.current = setTimeout(connect, reconnectInterval)
      }
    }

    ws.onerror = () => {
      ws.close()
    }
  }, [sessionId, onMessage, onOpen, onClose, autoReconnect, reconnectInterval])

  useEffect(() => {
    connect()
    return () => {
      if (reconnectRef.current) clearTimeout(reconnectRef.current)
      wsRef.current?.close()
    }
  }, [connect])

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  return { send }
}
