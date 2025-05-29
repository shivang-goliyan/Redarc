import { defineStore } from 'pinia'
import type { DashboardSummary, RiskTrendPoint, TopHost } from '~/types'

export const useDashboardStore = defineStore('dashboard', {
  state: () => ({
    summary: null as DashboardSummary | null,
    riskTrend: [] as RiskTrendPoint[],
    topHosts: [] as TopHost[],
    loading: false,
  }),

  actions: {
    async fetchSummary() {
      const api = useApi()
      this.summary = await api.get<DashboardSummary>('/dashboard/summary/')
    },

    async fetchRiskTrend(days = 30) {
      const api = useApi()
      this.riskTrend = await api.get<RiskTrendPoint[]>(
        `/dashboard/risk-trend/?days=${days}`,
      )
    },

    async fetchTopHosts(limit = 10) {
      const api = useApi()
      this.topHosts = await api.get<TopHost[]>(
        `/dashboard/top-hosts/?limit=${limit}`,
      )
    },
  },
})
