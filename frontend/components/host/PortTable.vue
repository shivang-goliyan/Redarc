<script setup lang="ts">
import type { PortDetail } from '~/types'

defineProps<{
  ports: PortDetail[]
}>()

function stateClass(state: string): string {
  if (state === 'open') return 'text-emerald-400'
  if (state === 'filtered') return 'text-amber-400'
  return 'text-gray-500'
}

function confidencePct(val: number): string {
  return `${(val * 100).toFixed(0)}%`
}
</script>

<template>
  <div class="overflow-x-auto">
    <table class="w-full text-sm">
      <thead>
        <tr class="border-b border-gray-800/60 text-left text-xs text-gray-500">
          <th class="px-5 py-2.5 font-medium">Port</th>
          <th class="px-5 py-2.5 font-medium">Protocol</th>
          <th class="px-5 py-2.5 font-medium">State</th>
          <th class="px-5 py-2.5 font-medium">Service</th>
          <th class="px-5 py-2.5 font-medium">Version</th>
          <th class="px-5 py-2.5 font-medium text-right">Confidence</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="port in ports"
          :key="`${port.port_number}-${port.protocol}`"
          class="border-t border-gray-800/40"
        >
          <td class="px-5 py-3 font-mono text-gray-200">{{ port.port_number }}</td>
          <td class="px-5 py-3 text-gray-400 uppercase text-xs">{{ port.protocol }}</td>
          <td class="px-5 py-3">
            <span :class="stateClass(port.state)" class="text-xs font-medium">
              {{ port.state }}
            </span>
          </td>
          <td class="px-5 py-3 text-gray-300">
            {{ port.fingerprint?.service_name || port.nmap_service || '\u2014' }}
          </td>
          <td class="px-5 py-3 font-mono text-xs text-gray-400">
            {{ port.fingerprint?.service_version || '\u2014' }}
          </td>
          <td class="px-5 py-3 text-right tabular-nums text-gray-400">
            {{ port.fingerprint ? confidencePct(port.fingerprint.confidence) : '\u2014' }}
          </td>
        </tr>
        <tr v-if="!ports.length">
          <td colspan="6" class="px-5 py-8 text-center text-gray-500">
            No ports found
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
