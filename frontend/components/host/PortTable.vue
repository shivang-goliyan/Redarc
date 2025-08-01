<script setup lang="ts">
import type { PortDetail } from '~/types'

defineProps<{
  ports: PortDetail[]
}>()

function stateClass(state: string): string {
  if (state === 'open') return 'text-accent-mint'
  if (state === 'filtered') return 'text-primary'
  return 'text-zinc-500'
}

function confidencePct(val: number): string {
  return `${(val * 100).toFixed(0)}%`
}
</script>

<template>
  <div class="overflow-x-auto">
    <table class="w-full text-left text-[11px] border-collapse">
      <thead>
        <tr class="bg-zinc-900 border-b border-zinc-800">
          <th class="p-3 text-zinc-500 font-bold">PORT</th>
          <th class="p-3 text-zinc-500 font-bold">PROTOCOL</th>
          <th class="p-3 text-zinc-500 font-bold">STATE</th>
          <th class="p-3 text-zinc-500 font-bold">SERVICE</th>
          <th class="p-3 text-zinc-500 font-bold">VERSION</th>
          <th class="p-3 text-zinc-500 font-bold text-right">CONFIDENCE</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="port in ports"
          :key="`${port.port_number}-${port.protocol}`"
          class="border-b border-zinc-800 hover:bg-zinc-900/30"
        >
          <td class="p-3 font-mono text-zinc-200 font-bold">{{ port.port_number }}</td>
          <td class="p-3 text-zinc-400 uppercase">{{ port.protocol }}</td>
          <td class="p-3">
            <span :class="[stateClass(port.state), 'font-bold uppercase']">
              {{ port.state }}
            </span>
          </td>
          <td class="p-3 text-zinc-300">
            {{ port.fingerprint?.service_name || port.nmap_service || '\u2014' }}
          </td>
          <td class="p-3 font-mono text-zinc-400">
            {{ port.fingerprint?.service_version || '\u2014' }}
          </td>
          <td class="p-3 text-right tabular-nums text-zinc-400">
            {{ port.fingerprint ? confidencePct(port.fingerprint.confidence) : '\u2014' }}
          </td>
        </tr>
        <tr v-if="!ports.length">
          <td colspan="6" class="p-8 text-center text-zinc-500 text-[10px] uppercase">
            No ports found
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
