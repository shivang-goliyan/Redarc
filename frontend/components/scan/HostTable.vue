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

function riskBadge(score: number | null): { text: string; cls: string } {
  if (score === null) return { text: '\u2014', cls: 'bg-zinc-700 text-zinc-400' }
  if (score >= 75) return { text: `${score.toFixed(1)} CRITICAL`, cls: 'bg-accent-crimson text-white' }
  if (score >= 50) return { text: `${score.toFixed(1)} HIGH`, cls: 'bg-orange-600 text-white' }
  if (score >= 25) return { text: `${score.toFixed(1)} MEDIUM`, cls: 'bg-zinc-600 text-zinc-200' }
  return { text: `${score.toFixed(1)} LOW`, cls: 'bg-zinc-700 text-zinc-300' }
}

function sortIcon(field: SortField): string {
  if (sortBy.value !== field) return ''
  return sortDir.value === 'asc' ? '\u25B2' : '\u25BC'
}
</script>

<template>
  <div class="bg-industrial border border-zinc-800">
    <div class="overflow-x-auto">
      <table class="w-full text-left text-[11px] border-collapse">
        <thead>
          <tr class="bg-zinc-900 border-b border-zinc-800">
            <th class="p-3 text-primary font-bold cursor-pointer hover:text-primary/80" @click="toggleSort('ip_address')">
              IP_ADDRESS {{ sortIcon('ip_address') }}
            </th>
            <th class="p-3 text-primary font-bold">HOSTNAME</th>
            <th class="p-3 text-primary font-bold">OS_DETECTED</th>
            <th class="p-3 text-primary font-bold cursor-pointer hover:text-primary/80 text-right" @click="toggleSort('port_count')">
              OPEN_PORTS {{ sortIcon('port_count') }}
            </th>
            <th class="p-3 text-primary font-bold cursor-pointer hover:text-primary/80 text-right" @click="toggleSort('risk_score')">
              RISK_SCORE {{ sortIcon('risk_score') }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="host in sorted"
            :key="host.host_id"
            class="border-b border-zinc-800 hover:bg-zinc-900/30 cursor-pointer transition-colors"
            @click="$router.push(`/hosts/${host.host_id}`)"
          >
            <td class="p-3 text-zinc-300 font-mono">{{ host.ip_address }}</td>
            <td class="p-3 text-primary">{{ host.hostname || '\u2014' }}</td>
            <td class="p-3 text-zinc-400">\u2014</td>
            <td class="p-3 text-right">
              <span class="border border-zinc-600 px-2 py-0.5 text-zinc-300 tabular-nums">
                {{ host.port_count }}
              </span>
            </td>
            <td class="p-3 text-right">
              <span :class="['px-2 py-0.5 text-[10px] font-bold', riskBadge(host.risk_score).cls]">
                {{ riskBadge(host.risk_score).text }}
              </span>
            </td>
          </tr>
          <tr v-if="!hosts.length">
            <td colspan="5" class="p-8 text-center text-zinc-500 text-[10px] uppercase">
              No hosts discovered
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
