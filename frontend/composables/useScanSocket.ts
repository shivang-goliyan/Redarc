import { ref, onUnmounted } from 'vue'

export interface ScanProgressData {
  phase: string
  pct: number
  message: string
}

export interface ScanCompletedData {
  host_count: number
  port_count: number
  duration_seconds: number | null
}

export interface ScanFailedData {
  error: string
}

type ScanWsMessage =
  | { type: 'scan.progress'; data: ScanProgressData }
  | { type: 'scan.completed'; data: ScanCompletedData }
  | { type: 'scan.failed'; data: ScanFailedData }

interface ScanSocketOptions {
  onProgress?: (data: ScanProgressData) => void
  onCompleted?: (data: ScanCompletedData) => void
  onFailed?: (data: ScanFailedData) => void
}

export function useScanSocket(scanId: string, opts: ScanSocketOptions = {}) {
  const connected = ref(false)
  const error = ref<string | null>(null)
  const progress = ref<ScanProgressData | null>(null)

  let ws: WebSocket | null = null
  let retryCount = 0
  let retryTimer: ReturnType<typeof setTimeout> | null = null
  const maxRetries = 5

  function getWsUrl(): string {
    const token = localStorage.getItem('access_token') || ''
    const config = useRuntimeConfig()
    const apiBase: string = config.public.apiBase as string

    // derive ws host from apiBase (http://host:port/api/v1 -> ws://host:port)
    let wsBase: string
    try {
      const url = new URL(apiBase)
      const proto = url.protocol === 'https:' ? 'wss:' : 'ws:'
      wsBase = `${proto}//${url.host}`
    } catch {
      wsBase = 'ws://localhost:8001'
    }

    return `${wsBase}/ws/scan/${scanId}/?token=${encodeURIComponent(token)}`
  }

  function connect() {
    if (ws) return

    error.value = null
    ws = new WebSocket(getWsUrl())

    ws.onopen = () => {
      connected.value = true
      retryCount = 0
    }

    ws.onclose = (ev) => {
      connected.value = false
      ws = null

      // 4001 = auth rejected, don't retry
      if (ev.code === 4001) {
        error.value = 'Authentication failed'
        return
      }

      if (retryCount < maxRetries) {
        const delay = Math.min(1000 * 2 ** retryCount, 16000)
        retryTimer = setTimeout(() => {
          retryCount++
          connect()
        }, delay)
      }
    }

    ws.onerror = () => {
      error.value = 'WebSocket error'
    }

    ws.onmessage = (ev) => {
      let msg: ScanWsMessage
      try {
        msg = JSON.parse(ev.data)
      } catch {
        return
      }

      switch (msg.type) {
        case 'scan.progress':
          progress.value = msg.data
          opts.onProgress?.(msg.data)
          break
        case 'scan.completed':
          opts.onCompleted?.(msg.data)
          disconnect()
          break
        case 'scan.failed':
          error.value = msg.data.error
          opts.onFailed?.(msg.data)
          disconnect()
          break
      }
    }
  }

  function disconnect() {
    if (retryTimer) {
      clearTimeout(retryTimer)
      retryTimer = null
    }
    if (ws) {
      ws.close()
      ws = null
    }
    connected.value = false
  }

  onUnmounted(disconnect)

  return { connected, error, progress, connect, disconnect }
}
