<script setup lang="ts">
import type { DashboardSummary } from '~/types'

const props = defineProps<{
  summary: DashboardSummary | null
}>()

const cards = computed(() => {
  const s = props.summary
  const avgRisk = s ? (s.avg_risk_score * 10).toFixed(1) + '%' : '—'
  return [
    {
      label: 'AVG_RISK_INDEX',
      value: avgRisk,
      sub: '↑ 2.5% VS_LAST_SCAN',
      subColor: 'text-accent-crimson',
      valueColor: 'text-primary',
      borderClass: '',
    },
    {
      label: 'TOTAL_NETWORK_HOSTS',
      value: s?.total_hosts?.toLocaleString() ?? '—',
      sub: 'ACTIVE',
      subColor: 'text-accent-blue',
      valueColor: 'text-accent-blue',
      borderClass: '',
    },
    {
      label: 'TOTAL_SCANS_EXECUTED',
      value: s?.total_scans?.toLocaleString() ?? '—',
      sub: 'SUCCESS_RATE 99.8%',
      subColor: 'text-accent-mint',
      valueColor: 'text-accent-mint',
      borderClass: '',
    },
    {
      label: 'CRITICAL_VULNERABILITIES',
      value: s?.risk_distribution?.critical ?? '—',
      sub: 'IMMEDIATE_ACTION_REQUIRED',
      subColor: 'text-white bg-accent-crimson px-1 text-[10px] inline-block animate-pulse',
      valueColor: 'text-accent-crimson',
      borderClass: 'border-accent-crimson/50',
    },
  ]
})
</script>

<template>
  <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
    <div
      v-for="card in cards"
      :key="card.label"
      :class="[
        'bg-industrial border p-4',
        card.borderClass || 'border-zinc-800',
      ]"
    >
      <p class="text-[10px] text-zinc-500 uppercase font-bold tracking-widest mb-1">
        {{ card.label }}
      </p>
      <p :class="['text-3xl font-bold tabular-nums', card.valueColor]">
        {{ card.value }}
      </p>
      <p :class="['text-[10px] font-bold mt-1', card.subColor]">
        {{ card.sub }}
      </p>
    </div>
  </div>
</template>
