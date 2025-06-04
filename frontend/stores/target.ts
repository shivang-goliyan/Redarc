import { defineStore } from 'pinia'
import type { ScanTarget, PaginatedResponse } from '~/types'

export const useTargetStore = defineStore('target', {
  state: () => ({
    targets: [] as ScanTarget[],
    loading: false,
  }),

  actions: {
    async fetchTargets(search?: string) {
      this.loading = true
      try {
        const api = useApi()
        const qs = search ? `?search=${encodeURIComponent(search)}` : ''
        const data = await api.get<PaginatedResponse<ScanTarget>>(
          `/scanner/targets/${qs}`,
        )
        this.targets = data.results
      } finally {
        this.loading = false
      }
    },

    async createTarget(data: { name: string; target: string; port_range?: string }) {
      const api = useApi()
      const created = await api.post<ScanTarget>('/scanner/targets/', data)
      this.targets.unshift(created)
      return created
    },
  },
})
