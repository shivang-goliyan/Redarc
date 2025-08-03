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
  count?: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface DashboardSummary {
  total_hosts: number
  total_scans: number
  total_cves: number
  avg_risk_score: number
  risk_distribution: {
    low: number
    medium: number
    high: number
    critical: number
  }
}

export interface RiskTrendPoint {
  period: string
  avg_score: number
  max_score: number
  host_count: number
}

export interface TopHost {
  host_id: string
  ip_address: string
  hostname: string | null
  risk_score: number
  open_port_count: number
  top_cve: {
    id: string
    cvss_v3_score: number
    description: string
  } | null
}

export interface PortDetail {
  port_number: number
  protocol: string
  state: string
  nmap_service: string | null
  fingerprint: {
    service_name: string
    service_version: string | null
    confidence: number
    cpe_string: string | null
  } | null
}

export interface HostCVEDetail {
  cve: {
    id: string
    description: string
    cvss_v3_score: number
    severity: string
    exploit_available: boolean
    patch_available: boolean
  }
  match_confidence: number
  port_number: number
  service_name: string | null
}

export interface RiskHistoryPoint {
  period: string
  avg_score: number
  max_score: number
  min_score: number
}

export interface RiskFactors {
  cvss_base: number | null
  exploit_available: boolean
  patch_available: boolean
  exposure_multiplier: number
  service_type: string
  service_weight: number
  data_sensitivity: number
  bayesian_prior: number | null
  bayesian_posterior: number
}

export interface RiskScoreDetail {
  id: string
  host: string
  host_ip: string
  scan: string
  score: number
  p_exploitable: number
  p_impact: number
  factors: RiskFactors
  prior_score: number | null
  scored_at: string
}

export interface ScanDetailHost {
  host_id: string
  ip_address: string
  hostname: string | null
  is_up: boolean
  port_count: number
  risk_score: number | null
  cve_count: number
}

export interface ScanDetail extends Scan {
  hosts: ScanDetailHost[]
}

export interface ComparisonScanRef {
  id: string
  name: string | null
  created_at: string
}

export interface ComparisonSummary {
  hosts_added: number
  hosts_removed: number
  ports_opened: number
  ports_closed: number
  new_cves: number
  resolved_cves: number
  risk_delta: number
}

export interface ComparisonPortOpened {
  port: number
  protocol: string
  service: string | null
}

export interface ComparisonPortClosed {
  port: number
  protocol: string
}

export interface ComparisonVersionChange {
  port: number
  protocol: string
  service: string | null
  old_version: string | null
  new_version: string | null
}

export interface ComparisonHostChange {
  ip_address: string
  hostname: string | null
  host_id: string
  ports_opened: ComparisonPortOpened[]
  ports_closed: ComparisonPortClosed[]
  version_changes: ComparisonVersionChange[]
  new_cves: string[]
  resolved_cves: string[]
  risk_delta: number | null
}

export interface ComparisonHostRef {
  ip_address: string
  hostname: string | null
  host_id: string
}

export interface ScanComparison {
  scan_a: ComparisonScanRef
  scan_b: ComparisonScanRef
  summary: ComparisonSummary
  hosts_added: ComparisonHostRef[]
  hosts_removed: ComparisonHostRef[]
  changes: ComparisonHostChange[]
}

