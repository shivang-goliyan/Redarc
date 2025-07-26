<script setup lang="ts">
import type { TopHost } from '~/types'

defineProps<{
  hosts: TopHost[]
}>()

function severityBadge(score: number): { text: string; cls: string } {
  if (score >= 75) return { text: 'CRITICAL', cls: 'bg-accent-crimson text-white' }
  if (score >= 50) return { text: 'HIGH', cls: 'bg-orange-600 text-white' }
  if (score >= 25) return { text: 'MEDIUM', cls: 'bg-accent-blue text-white' }
  return { text: 'LOW', cls: 'bg-zinc-700 text-zinc-300' }
}
</script>

<template>
  <div class="bg-industrial border border-zinc-800">
    <div class="p-4 border-b border-zinc-800 bg-zinc-900/50 flex justify-between items-center">
      <h3 class="text-xs font-bold tracking-widest uppercase">SYSTEM_ACTIVITY_LOG</h3>
      <span class="text-[10px] text-primary">LIVE_STREAMING...</span>
    </div>
    <div class="overflow-x-auto">
      <table class="w-full text-left text-[11px] border-collapse">
        <thead>
          <tr class="bg-zinc-900 border-b border-zinc-800">
            <th class="p-3 text-zinc-500 font-bold">IP_ADDRESS</th>
            <th class="p-3 text-zinc-500 font-bold">HOSTNAME</th>
            <th class="p-3 text-zinc-500 font-bold">RISK_SCORE</th>
            <th class="p-3 text-zinc-500 font-bold">SEVERITY</th>
            <th class="p-3 text-zinc-500 font-bold">TOP_CVE</th>
            <th class="p-3 text-zinc-500 font-bold text-right">PORTS</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="host in hosts.slice(0, 10)"
            :key="host.host_id"
            class="border-b border-zinc-800 hover:bg-zinc-900/30 cursor-pointer transition-colors"
            @click="$router.push(`/hosts/${host.host_id}`)"
          >
            <td class="p-3 text-zinc-300 font-mono">{{ host.ip_address }}</td>
            <td class="p-3 font-bold">{{ host.hostname || '—' }}</td>
            <td class="p-3 text-primary tabular-nums">{{ host.risk_score }}</td>
            <td class="p-3">
              <span :class="['px-2 py-0.5 text-[10px] font-bold', severityBadge(host.risk_score).cls]">
                {{ severityBadge(host.risk_score).text }}
              </span>
            </td>
            <td class="p-3 text-zinc-400 font-mono">{{ host.top_cve?.id ?? '—' }}</td>
            <td class="p-3 text-right tabular-nums text-zinc-300">{{ host.open_port_count }}</td>
          </tr>
          <tr v-if="!hosts.length">
            <td colspan="6" class="p-8 text-center text-zinc-500 text-[10px] uppercase">
              No host data — run a scan to populate
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
