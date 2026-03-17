import { useEffect, useRef } from 'react'

interface Options {
  onMessage: (data: unknown) => void
  onOpen?: () => void
  onClose?: () => void
  autoReconnect?: boolean
  reconnectInterval?: number
}

export function useWebSocket(sessionId: string | null, options: Options) {
  const socketRef = useRef<WebSocket | null>(null)
  const reconnectTimerRef = useRef<number | null>(null)
  const optionsRef = useRef(options)

  optionsRef.current = options

  useEffect(() => {
    if (!sessionId) {
      return undefined
    }

    let isDisposed = false

    const connect = () => {
      if (isDisposed) {
        return
      }

      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const socket = new WebSocket(`${protocol}://${window.location.host}/ws/${sessionId}`)
      socketRef.current = socket

      socket.onopen = () => {
        optionsRef.current.onOpen?.()
      }

      socket.onmessage = (event) => {
        try {
          optionsRef.current.onMessage(JSON.parse(event.data))
        } catch {
          optionsRef.current.onMessage(event.data)
        }
      }

      socket.onclose = () => {
        optionsRef.current.onClose?.()

        if (!isDisposed && optionsRef.current.autoReconnect !== false) {
          reconnectTimerRef.current = window.setTimeout(
            connect,
            optionsRef.current.reconnectInterval ?? 3000,
          )
        }
      }

      socket.onerror = () => {
        socket.close()
      }
    }

    connect()

    return () => {
      isDisposed = true

      if (reconnectTimerRef.current !== null) {
        window.clearTimeout(reconnectTimerRef.current)
      }

      socketRef.current?.close()
      socketRef.current = null
    }
  }, [sessionId])

  return {
    send: (payload: unknown) => {
      if (socketRef.current?.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify(payload))
      }
    },
  }
}
