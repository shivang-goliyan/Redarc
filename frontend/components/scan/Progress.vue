<script setup lang="ts">
import type { ScanProgressData } from '~/composables/useScanSocket'

defineProps<{
  progress: ScanProgressData | null
  connected: boolean
  error: string | null
}>()

function phaseLabel(phase: string): string {
  const labels: Record<string, string> = {
    DISCOVERY: 'Host Discovery',
    PORT_SCAN: 'Port Scanning',
    FINGERPRINT: 'Fingerprinting',
    CVE_LOOKUP: 'CVE Lookup',
    RISK_SCORING: 'Risk Scoring',
  }
  return labels[phase] || phase
}
</script>

<template>
  <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-6">
    <div class="mb-4 flex items-center justify-between">
      <h3 class="text-sm font-medium text-gray-300">Scan in progress</h3>
      <span
        :class="[
          'inline-flex items-center gap-1.5 text-xs',
          connected ? 'text-emerald-400' : 'text-gray-500',
        ]"
      >
        <span
          :class="[
            'h-1.5 w-1.5 rounded-full',
            connected ? 'bg-emerald-400 animate-pulse' : 'bg-gray-500',
          ]"
        />
        {{ connected ? 'Live' : 'Connecting...' }}
      </span>
    </div>

    <div v-if="error" class="mb-4 rounded-lg bg-red-500/10 px-4 py-3 text-sm text-red-400">
      {{ error }}
    </div>

    <div v-if="progress" class="space-y-3">
      <div class="flex items-baseline justify-between text-sm">
        <span class="text-gray-200">{{ phaseLabel(progress.phase) }}</span>
        <span class="tabular-nums text-gray-400">{{ Math.round(progress.pct) }}%</span>
      </div>

      <div class="h-2 overflow-hidden rounded-full bg-gray-800">
        <div
          class="h-full rounded-full bg-accent transition-all duration-300"
          :style="{ width: `${progress.pct}%` }"
        />
      </div>

      <p v-if="progress.message" class="text-xs text-gray-500">
        {{ progress.message }}
      </p>
    </div>

    <div v-else class="flex items-center gap-3 text-sm text-gray-500">
      <div class="h-4 w-4 animate-spin rounded-full border-2 border-gray-600 border-t-accent" />
      Waiting for scan data...
    </div>
  </div>
</template>
