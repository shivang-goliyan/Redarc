import { defineStore } from 'pinia'
import type { Scan, ScanDetail, ScanComparison, PaginatedResponse } from '~/types'

interface ScanFilters {
  status?: string
  target?: string
  search?: string
  page?: number
}

export const useScanStore = defineStore('scan', {
  state: () => ({
    scans: [] as Scan[],
    currentScan: null as ScanDetail | null,
    comparison: null as ScanComparison | null,
    loading: false,
    total: 0,
  }),

  actions: {
    async fetchScans(filters: ScanFilters = {}) {
      this.loading = true
      try {
        const api = useApi()
        const params = new URLSearchParams()
        if (filters.status) params.set('status', filters.status)
        if (filters.target) params.set('target', filters.target)
        if (filters.search) params.set('search', filters.search)
        if (filters.page) params.set('page', String(filters.page))
        const qs = params.toString()
        const data = await api.get<PaginatedResponse<Scan>>(
          `/scans/${qs ? '?' + qs : ''}`,
        )
        this.scans = data.results
        this.total = data.count ?? data.results.length
      } finally {
        this.loading = false
      }
    },

    async createScan(data: { target: string; name?: string }) {
      const api = useApi()
      return api.post<Scan>('/scans/', data)
    },

    async fetchScanDetail(id: string) {
      const api = useApi()
      this.currentScan = await api.get<ScanDetail>(`/scans/${id}/`)
      return this.currentScan
    },

    async fetchComparison(scanA: string, scanB: string) {
      const api = useApi()
      this.comparison = await api.get<ScanComparison>(
        `/scans/compare/?scan_a=${scanA}&scan_b=${scanB}`,
      )
      return this.comparison
    },
  },
})
