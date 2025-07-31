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
      label: 'EXPLOITS',
      value: String(f.cvss_base),
      weight: f.cvss_base / 10,
      color: '#CCFF00',
    })
  }

  items.push({
    label: 'SENSITIVITY',
    value: `${(f.data_sensitivity * 10).toFixed(1)}`,
    weight: f.data_sensitivity,
    color: '#CCFF00',
  })

  items.push({
    label: 'EXPOSURE',
    value: `${(f.exposure_multiplier * 10).toFixed(1)}`,
    weight: f.exposure_multiplier,
    color: '#CCFF00',
  })

  return items
})
</script>

<template>
  <div class="grid grid-cols-3 gap-4">
    <div
      v-for="f in factors"
      :key="f.label"
      class="border border-primary/30 bg-primary/5 p-4"
    >
      <div class="h-20 mb-3 bg-primary/10 border border-primary/20 flex items-end p-2">
        <div
          class="w-full transition-all duration-500"
          :style="{ height: `${f.weight * 100}%`, backgroundColor: f.color, opacity: 0.6 }"
        />
      </div>
      <div class="flex justify-between items-baseline">
        <span class="text-[10px] text-zinc-400 font-bold uppercase">{{ f.label }}</span>
        <span class="text-sm font-bold text-primary tabular-nums">{{ f.value }}</span>
      </div>
    </div>
  </div>
</template>
