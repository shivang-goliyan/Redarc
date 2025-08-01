<script setup lang="ts">
import type { HostCVEDetail } from '~/types'

defineProps<{
  cves: HostCVEDetail[]
}>()

function severityBadge(severity: string): string {
  const s = severity.toLowerCase()
  if (s === 'critical') return 'bg-accent-crimson text-white'
  if (s === 'high') return 'bg-orange-600 text-white'
  if (s === 'medium') return 'bg-primary/80 text-black'
  return 'bg-zinc-700 text-zinc-300'
}
</script>

<template>
  <div class="overflow-x-auto">
    <table class="w-full text-left text-[11px] border-collapse">
      <thead>
        <tr class="bg-zinc-900 border-b border-zinc-800">
          <th class="p-3 text-zinc-500 font-bold">CVE_ID</th>
          <th class="p-3 text-zinc-500 font-bold">SEVERITY</th>
          <th class="p-3 text-zinc-500 font-bold text-right">CVSS SCORE</th>
          <th class="p-3 text-zinc-500 font-bold text-center">EXPLOIT_AVAIL</th>
          <th class="p-3 text-zinc-500 font-bold">LAST_SEEN</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="entry in cves"
          :key="entry.cve.id"
          class="border-b border-zinc-800 hover:bg-zinc-900/30"
        >
          <td class="p-3">
            <div>
              <p class="text-primary font-bold">{{ entry.cve.id }}</p>
              <p class="text-zinc-500 text-[10px] mt-0.5 max-w-xs truncate">{{ entry.cve.description }}</p>
            </div>
          </td>
          <td class="p-3">
            <span :class="['px-2 py-0.5 text-[10px] font-bold uppercase', severityBadge(entry.cve.severity)]">
              {{ entry.cve.severity }}
            </span>
          </td>
          <td class="p-3 text-right tabular-nums font-mono text-zinc-300 font-bold">
            {{ entry.cve.cvss_v3_score }}
          </td>
          <td class="p-3 text-center">
            <span v-if="entry.cve.exploit_available" class="text-accent-crimson font-bold">YES</span>
            <span v-else class="text-zinc-600">NO</span>
          </td>
          <td class="p-3 text-zinc-400">
            {{ entry.cve.published_at ? new Date(entry.cve.published_at).toISOString().slice(0, 16).replace('T', ' ') : '\u2014' }}
          </td>
        </tr>
        <tr v-if="!cves.length">
          <td colspan="5" class="p-8 text-center text-zinc-500 text-[10px] uppercase">
            No CVEs matched
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
