import { defineStore } from 'pinia'
import type { Host, PortDetail, HostCVEDetail, RiskHistoryPoint, RiskScoreDetail } from '~/types'

export const useHostStore = defineStore('host', {
  state: () => ({
    host: null as (Host & { latest_risk_score?: RiskScoreDetail | null }) | null,
    ports: [] as PortDetail[],
    cves: [] as HostCVEDetail[],
    riskHistory: [] as RiskHistoryPoint[],
    loading: false,
  }),

  actions: {
    async fetchHost(id: string) {
      this.loading = true
      try {
        const api = useApi()
        this.host = await api.get<Host & { latest_risk_score?: RiskScoreDetail | null }>(
          `/scanner/hosts/${id}/`,
        )
      } finally {
        this.loading = false
      }
    },

    async fetchPorts(hostId: string) {
      const api = useApi()
      this.ports = await api.get<PortDetail[]>(
        `/scanner/hosts/${hostId}/ports/`,
      )
    },

    async fetchCVEs(hostId: string) {
      const api = useApi()
      this.cves = await api.get<HostCVEDetail[]>(
        `/scanner/hosts/${hostId}/cves/`,
      )
    },

    async fetchRiskHistory(hostId: string, days = 30) {
      const api = useApi()
      this.riskHistory = await api.get<RiskHistoryPoint[]>(
        `/scanner/hosts/${hostId}/risk-history/?days=${days}`,
      )
    },

    async updateHost(id: string, data: { exposure?: string; data_sensitivity?: number }) {
      const api = useApi()
      this.host = await api.patch<Host & { latest_risk_score?: RiskScoreDetail | null }>(
        `/scanner/hosts/${id}/`,
        data,
      )
    },
  },
})
