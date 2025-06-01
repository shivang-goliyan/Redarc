<script setup lang="ts">
import type { TopHost } from '~/types'

defineProps<{
  hosts: TopHost[]
}>()

function riskBadgeClass(score: number): string {
  if (score >= 75) return 'bg-risk-critical/15 text-risk-critical'
  if (score >= 50) return 'bg-risk-high/15 text-risk-high'
  if (score >= 25) return 'bg-risk-medium/15 text-risk-medium'
  return 'bg-risk-low/15 text-risk-low'
}
</script>

<template>
  <div class="rounded-xl border border-gray-800/60 bg-surface-raised">
    <div class="px-5 py-4">
      <h3 class="text-sm font-medium text-gray-400">Top Hosts by Risk</h3>
    </div>
    <div class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead>
          <tr class="border-t border-gray-800/60 text-left text-xs text-gray-500">
            <th class="px-5 py-2.5 font-medium">IP Address</th>
            <th class="px-5 py-2.5 font-medium">Hostname</th>
            <th class="px-5 py-2.5 font-medium">Risk</th>
            <th class="px-5 py-2.5 font-medium">Top CVE</th>
            <th class="px-5 py-2.5 font-medium text-right">Ports</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="host in hosts.slice(0, 10)"
            :key="host.host_id"
            class="border-t border-gray-800/40 cursor-pointer transition-colors hover:bg-surface-overlay/50"
            @click="$router.push(`/hosts/${host.host_id}`)"
          >
            <td class="px-5 py-3 font-mono text-gray-200">
              {{ host.ip_address }}
            </td>
            <td class="px-5 py-3 text-gray-400">
              {{ host.hostname || '—' }}
            </td>
            <td class="px-5 py-3">
              <span
                :class="[
                  'inline-block rounded-md px-2 py-0.5 text-xs font-semibold tabular-nums',
                  riskBadgeClass(host.risk_score),
                ]"
              >
                {{ host.risk_score }}
              </span>
            </td>
            <td class="px-5 py-3 font-mono text-xs text-gray-400">
              {{ host.top_cve?.id ?? '—' }}
            </td>
            <td class="px-5 py-3 text-right tabular-nums text-gray-300">
              {{ host.open_port_count }}
            </td>
          </tr>
          <tr v-if="!hosts.length">
            <td colspan="5" class="px-5 py-8 text-center text-gray-500">
              No host data yet
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
