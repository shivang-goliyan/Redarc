<script setup lang="ts">
import type { ScanProgressData } from '~/composables/useScanSocket'

defineProps<{
  progress: ScanProgressData | null
  connected: boolean
  error: string | null
}>()

function phaseLabel(phase: string): string {
  const labels: Record<string, string> = {
    DISCOVERY: 'HOST_DISCOVERY',
    PORT_SCAN: 'PORT_SCANNING',
    FINGERPRINT: 'FINGERPRINTING',
    CVE_LOOKUP: 'CVE_LOOKUP',
    RISK_SCORING: 'RISK_SCORING',
  }
  return labels[phase] || phase
}
</script>

<template>
  <div class="bg-industrial border border-zinc-800 p-6">
    <div class="mb-4 flex items-center justify-between">
      <h3 class="text-xs font-bold text-zinc-300 uppercase tracking-widest">Scan in progress</h3>
      <span
        :class="[
          'flex items-center gap-1.5 text-[10px] font-bold',
          connected ? 'text-accent-mint' : 'text-zinc-500',
        ]"
      >
        <span
          :class="[
            'w-1.5 h-1.5 rounded-full',
            connected ? 'bg-accent-mint shadow-[0_0_5px_#00FF99] animate-pulse' : 'bg-zinc-500',
          ]"
        />
        {{ connected ? 'LIVE' : 'CONNECTING...' }}
      </span>
    </div>

    <div v-if="error" class="mb-4 border border-accent-crimson/30 bg-accent-crimson/5 px-4 py-3 text-xs text-accent-crimson">
      {{ error }}
    </div>

    <div v-if="progress" class="space-y-3">
      <div class="flex items-baseline justify-between text-xs">
        <span class="text-primary font-bold">{{ phaseLabel(progress.phase) }}</span>
        <span class="tabular-nums text-zinc-400">{{ Math.round(progress.pct) }}%</span>
      </div>

      <div class="h-1 bg-zinc-800">
        <div
          class="h-full bg-primary transition-all duration-300"
          :style="{ width: `${progress.pct}%` }"
        />
      </div>

      <p v-if="progress.message" class="text-[10px] text-zinc-500">
        {{ progress.message }}
      </p>
    </div>

    <div v-else class="flex items-center gap-3 text-xs text-zinc-500">
      <div class="h-4 w-4 animate-spin border-2 border-zinc-600 border-t-primary" />
      Waiting for scan data...
    </div>
  </div>
</template>
