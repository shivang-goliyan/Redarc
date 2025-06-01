<script setup lang="ts">
import { Server, Activity, TrendingUp, ShieldAlert } from 'lucide-vue-next'
import type { DashboardSummary } from '~/types'

const props = defineProps<{
  summary: DashboardSummary | null
}>()

const cards = computed(() => {
  const s = props.summary
  return [
    {
      label: 'Total Hosts',
      value: s?.total_hosts ?? '—',
      icon: Server,
      color: 'text-blue-400',
      bg: 'bg-blue-400/10',
    },
    {
      label: 'Completed Scans',
      value: s?.total_scans ?? '—',
      icon: Activity,
      color: 'text-emerald-400',
      bg: 'bg-emerald-400/10',
    },
    {
      label: 'Avg Risk Score',
      value: s ? s.avg_risk_score.toFixed(1) : '—',
      icon: TrendingUp,
      color: riskAccent(s?.avg_risk_score),
      bg: riskBg(s?.avg_risk_score),
    },
    {
      label: 'Critical Hosts',
      value: s?.risk_distribution.critical ?? '—',
      icon: ShieldAlert,
      color: 'text-risk-critical',
      bg: 'bg-risk-critical/10',
    },
  ]
})

function riskAccent(score?: number): string {
  if (score == null) return 'text-gray-400'
  if (score >= 75) return 'text-risk-critical'
  if (score >= 50) return 'text-risk-high'
  if (score >= 25) return 'text-risk-medium'
  return 'text-risk-low'
}

function riskBg(score?: number): string {
  if (score == null) return 'bg-gray-400/10'
  if (score >= 75) return 'bg-risk-critical/10'
  if (score >= 50) return 'bg-risk-high/10'
  if (score >= 25) return 'bg-risk-medium/10'
  return 'bg-risk-low/10'
}
</script>

<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
    <div
      v-for="card in cards"
      :key="card.label"
      class="rounded-xl border border-gray-800/60 bg-surface-raised p-5"
    >
      <div class="flex items-center justify-between">
        <span class="text-sm text-gray-400">{{ card.label }}</span>
        <div :class="['rounded-lg p-2', card.bg]">
          <component :is="card.icon" :class="['h-4 w-4', card.color]" />
        </div>
      </div>
      <p class="mt-2 text-2xl font-bold tabular-nums">{{ card.value }}</p>
    </div>
  </div>
</template>
