<script setup lang="ts">
import type { ScanDetailHost } from '~/types'

const props = defineProps<{
  hosts: ScanDetailHost[]
}>()

type SortField = 'ip_address' | 'port_count' | 'risk_score' | 'cve_count'
const sortBy = ref<SortField>('risk_score')
const sortDir = ref<'asc' | 'desc'>('desc')

function toggleSort(field: SortField) {
  if (sortBy.value === field) {
    sortDir.value = sortDir.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortBy.value = field
    sortDir.value = 'desc'
  }
}

const sorted = computed(() => {
  const items = [...props.hosts]
  const dir = sortDir.value === 'asc' ? 1 : -1

  return items.sort((a, b) => {
    if (sortBy.value === 'ip_address') {
      return dir * a.ip_address.localeCompare(b.ip_address)
    }
    const av = a[sortBy.value] ?? -1
    const bv = b[sortBy.value] ?? -1
    return dir * ((av as number) - (bv as number))
  })
})

function riskBadge(score: number | null): string {
  if (score === null) return 'bg-gray-700/50 text-gray-500'
  if (score >= 75) return 'bg-risk-critical/15 text-risk-critical'
  if (score >= 50) return 'bg-risk-high/15 text-risk-high'
  if (score >= 25) return 'bg-risk-medium/15 text-risk-medium'
  return 'bg-risk-low/15 text-risk-low'
}

function sortIcon(field: SortField): string {
  if (sortBy.value !== field) return ''
  return sortDir.value === 'asc' ? '\u25B2' : '\u25BC'
}
</script>

<template>
  <div class="rounded-xl border border-gray-800/60 bg-surface-raised">
    <div class="px-5 py-4">
      <h3 class="text-sm font-medium text-gray-400">
        Discovered Hosts
        <span class="ml-1 text-gray-600">({{ hosts.length }})</span>
      </h3>
    </div>
    <div class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead>
          <tr class="border-t border-gray-800/60 text-left text-xs text-gray-500">
            <th
              class="cursor-pointer px-5 py-2.5 font-medium hover:text-gray-300"
              @click="toggleSort('ip_address')"
            >
              IP Address {{ sortIcon('ip_address') }}
            </th>
            <th class="px-5 py-2.5 font-medium">Hostname</th>
            <th
              class="cursor-pointer px-5 py-2.5 font-medium text-right hover:text-gray-300"
              @click="toggleSort('port_count')"
            >
              Ports {{ sortIcon('port_count') }}
            </th>
            <th
              class="cursor-pointer px-5 py-2.5 font-medium text-right hover:text-gray-300"
              @click="toggleSort('cve_count')"
            >
              CVEs {{ sortIcon('cve_count') }}
            </th>
            <th
              class="cursor-pointer px-5 py-2.5 font-medium text-right hover:text-gray-300"
              @click="toggleSort('risk_score')"
            >
              Risk {{ sortIcon('risk_score') }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="host in sorted"
            :key="host.host_id"
            class="border-t border-gray-800/40 cursor-pointer transition-colors hover:bg-surface-overlay/50"
            @click="$router.push(`/hosts/${host.host_id}`)"
          >
            <td class="px-5 py-3 font-mono text-gray-200">{{ host.ip_address }}</td>
            <td class="px-5 py-3 text-gray-400">{{ host.hostname || '\u2014' }}</td>
            <td class="px-5 py-3 text-right tabular-nums text-gray-300">{{ host.port_count }}</td>
            <td class="px-5 py-3 text-right tabular-nums text-gray-300">{{ host.cve_count }}</td>
            <td class="px-5 py-3 text-right">
              <span
                :class="[
                  'inline-block rounded-md px-2 py-0.5 text-xs font-semibold tabular-nums',
                  riskBadge(host.risk_score),
                ]"
              >
                {{ host.risk_score !== null ? host.risk_score : '\u2014' }}
              </span>
            </td>
          </tr>
          <tr v-if="!hosts.length">
            <td colspan="5" class="px-5 py-8 text-center text-gray-500">
              No hosts discovered
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
