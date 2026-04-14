export function getWebSocketUrl(path = '/ws') {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const explicitOrigin = import.meta.env.VITE_WS_ORIGIN

  if (explicitOrigin) {
    const normalizedOrigin = explicitOrigin.replace(/\/$/, '')
    return `${normalizedOrigin}${normalizedPath}`
  }

  if (import.meta.env.DEV) {
    return `${wsProtocol}//127.0.0.1:8000${normalizedPath}`
  }

  return `${wsProtocol}//${window.location.host}${normalizedPath}`
}

export function createReconnectableWebSocket(path = '/ws', options = {}) {
  const {
    onOpen,
    onMessage,
    onClose,
    onError,
    reconnectDelay = 2000,
  } = options

  let socket = null
  let reconnectTimer = null
  let closedManually = false

  const connect = () => {
    clearTimeout(reconnectTimer)
    socket = new WebSocket(getWebSocketUrl(path))

    socket.onopen = (event) => {
      onOpen?.(event)
    }

    socket.onmessage = (event) => {
      onMessage?.(event)
    }

    socket.onerror = (event) => {
      onError?.(event)
    }

    socket.onclose = (event) => {
      onClose?.(event)
      if (!closedManually) {
        reconnectTimer = window.setTimeout(connect, reconnectDelay)
      }
    }
  }

  connect()

  return {
    get socket() {
      return socket
    },
    close() {
      closedManually = true
      clearTimeout(reconnectTimer)
      if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
        socket.close()
      }
    },
  }
}
