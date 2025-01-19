import { defineStore } from 'pinia'
import type { Scan, PaginatedResponse } from '~/types'

export const useScanStore = defineStore('scan', {
  state: () => ({
    scans: [] as Scan[],
    loading: false,
    total: 0,
  }),

  actions: {
    async fetchScans() {
      this.loading = true
      try {
        const api = useApi()
        const data = await api.get<PaginatedResponse<Scan>>('/scanner/scans/')
        this.scans = data.results
        this.total = data.count
      } finally {
        this.loading = false
      }
    },
  },
})
