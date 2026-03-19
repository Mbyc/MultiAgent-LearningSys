import { useEffect, useRef, useState } from 'react'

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
  const [readyState, setReadyState] = useState<'idle' | 'connecting' | 'open' | 'closed'>('idle')

  optionsRef.current = options

  useEffect(() => {
    if (!sessionId) {
      setReadyState('idle')
      return undefined
    }

    let isDisposed = false

    const connect = () => {
      if (isDisposed) {
        return
      }

      setReadyState('connecting')
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const socket = new WebSocket(`${protocol}://${window.location.host}/ws/${sessionId}`)
      socketRef.current = socket

      socket.onopen = () => {
        setReadyState('open')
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
        setReadyState('closed')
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
      setReadyState('idle')
    }
  }, [sessionId])

  return {
    send: (payload: unknown) => {
      if (socketRef.current?.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify(payload))
      }
    },
    readyState,
    isConnected: readyState === 'open',
  }
}
