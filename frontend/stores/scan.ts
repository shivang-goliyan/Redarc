import { defineStore } from 'pinia'
import type { Scan, PaginatedResponse } from '~/types'

interface ScanFilters {
  status?: string
  target?: string
  page?: number
}

export const useScanStore = defineStore('scan', {
  state: () => ({
    scans: [] as Scan[],
    currentScan: null as Scan | null,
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
        if (filters.page) params.set('page', String(filters.page))
        const qs = params.toString()
        const data = await api.get<PaginatedResponse<Scan>>(
          `/scanner/scans/${qs ? '?' + qs : ''}`,
        )
        this.scans = data.results
        this.total = data.count
      } finally {
        this.loading = false
      }
    },

    async createScan(data: { target: string; name?: string }) {
      const api = useApi()
      return api.post<Scan>('/scanner/scans/', data)
    },

    async fetchScanDetail(id: string) {
      const api = useApi()
      this.currentScan = await api.get<Scan>(`/scanner/scans/${id}/`)
      return this.currentScan
    },
  },
})
