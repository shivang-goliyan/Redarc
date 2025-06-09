<script setup lang="ts">
import type { HostCVEDetail } from '~/types'

defineProps<{
  cves: HostCVEDetail[]
}>()

function severityBadge(severity: string): string {
  const s = severity.toLowerCase()
  if (s === 'critical') return 'bg-risk-critical/15 text-risk-critical'
  if (s === 'high') return 'bg-risk-high/15 text-risk-high'
  if (s === 'medium') return 'bg-risk-medium/15 text-risk-medium'
  return 'bg-risk-low/15 text-risk-low'
}
</script>

<template>
  <div class="overflow-x-auto">
    <table class="w-full text-sm">
      <thead>
        <tr class="border-b border-gray-800/60 text-left text-xs text-gray-500">
          <th class="px-5 py-2.5 font-medium">CVE ID</th>
          <th class="px-5 py-2.5 font-medium">Severity</th>
          <th class="px-5 py-2.5 font-medium text-right">CVSS</th>
          <th class="px-5 py-2.5 font-medium">Description</th>
          <th class="px-5 py-2.5 font-medium text-center">Exploit</th>
          <th class="px-5 py-2.5 font-medium text-center">Patch</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="entry in cves"
          :key="entry.cve.id"
          class="border-t border-gray-800/40"
        >
          <td class="px-5 py-3 font-mono text-xs text-gray-200">
            {{ entry.cve.id }}
          </td>
          <td class="px-5 py-3">
            <span
              :class="[
                'inline-block rounded-md px-2 py-0.5 text-xs font-semibold capitalize',
                severityBadge(entry.cve.severity),
              ]"
            >
              {{ entry.cve.severity }}
            </span>
          </td>
          <td class="px-5 py-3 text-right tabular-nums font-mono text-gray-300">
            {{ entry.cve.cvss_v3_score }}
          </td>
          <td class="max-w-xs truncate px-5 py-3 text-gray-400" :title="entry.cve.description">
            {{ entry.cve.description }}
          </td>
          <td class="px-5 py-3 text-center">
            <span v-if="entry.cve.exploit_available" class="text-red-400 text-xs font-medium">YES</span>
            <span v-else class="text-gray-600 text-xs">\u2014</span>
          </td>
          <td class="px-5 py-3 text-center">
            <span v-if="entry.cve.patch_available" class="text-emerald-400 text-xs font-medium">YES</span>
            <span v-else class="text-gray-600 text-xs">\u2014</span>
          </td>
        </tr>
        <tr v-if="!cves.length">
          <td colspan="6" class="px-5 py-8 text-center text-gray-500">
            No CVEs matched
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
