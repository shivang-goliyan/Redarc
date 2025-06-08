<script setup lang="ts">
import type { RiskScoreDetail } from '~/types'

const props = defineProps<{
  riskScore: RiskScoreDetail
}>()

interface Factor {
  label: string
  value: string
  weight: number
  color: string
}

const factors = computed<Factor[]>(() => {
  const f = props.riskScore.factors
  const items: Factor[] = []

  if (f.cvss_base !== null) {
    items.push({
      label: 'CVSS Base',
      value: String(f.cvss_base),
      weight: f.cvss_base / 10,
      color: f.cvss_base >= 9 ? '#ef4444' : f.cvss_base >= 7 ? '#f97316' : '#eab308',
    })
  }

  items.push({
    label: 'Exposure',
    value: `${f.exposure_multiplier}x`,
    weight: f.exposure_multiplier,
    color: f.exposure_multiplier >= 0.9 ? '#ef4444' : f.exposure_multiplier >= 0.6 ? '#f97316' : '#22c55e',
  })

  items.push({
    label: 'Service Risk',
    value: `${f.service_type} (${f.service_weight})`,
    weight: f.service_weight,
    color: f.service_weight >= 0.8 ? '#ef4444' : f.service_weight >= 0.5 ? '#eab308' : '#22c55e',
  })

  items.push({
    label: 'Data Sensitivity',
    value: `${(f.data_sensitivity * 100).toFixed(0)}%`,
    weight: f.data_sensitivity,
    color: f.data_sensitivity >= 0.8 ? '#ef4444' : f.data_sensitivity >= 0.5 ? '#eab308' : '#22c55e',
  })

  if (f.exploit_available) {
    items.push({
      label: 'Exploit Available',
      value: 'Yes',
      weight: 1.0,
      color: '#ef4444',
    })
  }

  if (f.patch_available) {
    items.push({
      label: 'Patch Available',
      value: 'Yes',
      weight: 0.3,
      color: '#22c55e',
    })
  }

  return items
})
</script>

<template>
  <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-5">
    <h3 class="mb-4 text-sm font-medium text-gray-400">Risk Breakdown</h3>

    <div class="mb-5 flex items-center gap-6 text-sm">
      <div>
        <span class="text-gray-500">P(exploit)</span>
        <span class="ml-2 font-mono text-gray-200">{{ (riskScore.p_exploitable * 100).toFixed(1) }}%</span>
      </div>
      <div>
        <span class="text-gray-500">P(impact)</span>
        <span class="ml-2 font-mono text-gray-200">{{ (riskScore.p_impact * 100).toFixed(1) }}%</span>
      </div>
      <div v-if="riskScore.prior_score !== null">
        <span class="text-gray-500">Prior</span>
        <span class="ml-2 font-mono text-gray-200">{{ riskScore.prior_score }}</span>
      </div>
    </div>

    <div class="space-y-3">
      <div v-for="f in factors" :key="f.label" class="space-y-1">
        <div class="flex items-baseline justify-between text-xs">
          <span class="text-gray-400">{{ f.label }}</span>
          <span class="font-mono text-gray-300">{{ f.value }}</span>
        </div>
        <div class="h-1.5 overflow-hidden rounded-full bg-gray-800">
          <div
            class="h-full rounded-full transition-all duration-500"
            :style="{ width: `${f.weight * 100}%`, backgroundColor: f.color }"
          />
        </div>
      </div>
    </div>
  </div>
</template>
