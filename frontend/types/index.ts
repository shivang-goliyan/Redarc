export interface ScanTarget {
  id: string
  name: string
  target: string
  port_range: string
  notes: string | null
  created_at: string
  updated_at: string
}

export interface Scan {
  id: string
  target: string
  target_name: string
  name: string | null
  status: 'pending' | 'running' | 'completed' | 'failed'
  phase: string | null
  progress: number
  host_count: number
  port_count: number
  error_message: string | null
  started_at: string | null
  completed_at: string | null
  created_at: string
}

export interface Host {
  id: string
  ip_address: string
  hostname: string | null
  os_guess: string | null
  exposure: 'internet' | 'internal' | 'unknown'
  data_sensitivity: number
  first_seen: string
  last_seen: string
}

export interface ScanProgress {
  phase: string
  pct: number
  message: string
}

export interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}
