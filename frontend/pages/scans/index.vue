<script setup lang="ts">
import { Plus, Search, Radar } from 'lucide-vue-next'

const store = useScanStore()
const router = useRouter()

const statusFilter = ref('')
const searchQuery = ref('')
const loading = ref(true)

async function loadScans() {
  loading.value = true
  try {
    await store.fetchScans({
      status: statusFilter.value || undefined,
      search: searchQuery.value || undefined,
    })
  } catch {
    // handled in store
  } finally {
    loading.value = false
  }
}

watch([statusFilter], () => loadScans())

let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(searchQuery, () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadScans(), 300)
})

onMounted(loadScans)

const statuses = ['pending', 'running', 'completed', 'failed'] as const

function statusBadge(status: string): string {
  switch (status) {
    case 'running': return 'bg-blue-500/15 text-blue-400'
    case 'completed': return 'bg-emerald-500/15 text-emerald-400'
    case 'failed': return 'bg-red-500/15 text-red-400'
    default: return 'bg-gray-500/15 text-gray-400'
  }
}

function fmtDate(d: string | null): string {
  if (!d) return '\u2014'
  return new Date(d).toLocaleDateString('en-IN', {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}
</script>

<template>
  <div class="space-y-5">
    <div class="flex flex-wrap items-center gap-3">
      <div class="relative flex-1 min-w-[200px]">
        <Search class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-500" />
        <input
          v-model="searchQuery"
          type="text"
          placeholder="Search scans..."
          class="w-full rounded-lg border border-gray-800 bg-surface-raised py-2 pl-9 pr-3 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none"
        />
      </div>

      <select
        v-model="statusFilter"
        class="rounded-lg border border-gray-800 bg-surface-raised px-3 py-2 text-sm text-gray-300 focus:border-accent focus:outline-none"
      >
        <option value="">All statuses</option>
        <option v-for="s in statuses" :key="s" :value="s" class="capitalize">
          {{ s }}
        </option>
      </select>

      <button
        class="flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-hover transition-colors"
        @click="router.push('/scans/new')"
      >
        <Plus class="h-4 w-4" />
        New Scan
      </button>
    </div>

    <!-- Loading skeleton -->
    <CommonSkeletonLoader v-if="loading" variant="row" :count="4" />

    <!-- Empty state -->
    <div
      v-else-if="!store.scans.length"
      class="rounded-xl border border-gray-800/60 bg-surface-raised p-12 text-center"
    >
      <Radar class="mx-auto h-12 w-12 text-gray-600" />
      <h3 class="mt-4 text-sm font-medium text-gray-300">No scans yet</h3>
      <p class="mt-2 text-sm text-gray-500">
        Create your first scan to discover hosts and assess risk.
      </p>
      <button
        class="mt-5 inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-hover transition-colors"
        @click="router.push('/scans/new')"
      >
        <Plus class="h-4 w-4" />
        New Scan
      </button>
    </div>

    <!-- Scan table -->
    <div v-else class="rounded-xl border border-gray-800/60 bg-surface-raised">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-gray-800/60 text-left text-xs text-gray-500">
              <th class="px-5 py-2.5 font-medium">Name</th>
              <th class="px-5 py-2.5 font-medium">Target</th>
              <th class="px-5 py-2.5 font-medium">Status</th>
              <th class="px-5 py-2.5 font-medium text-right">Hosts</th>
              <th class="px-5 py-2.5 font-medium text-right">Ports</th>
              <th class="px-5 py-2.5 font-medium">Date</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="scan in store.scans"
              :key="scan.id"
              class="border-t border-gray-800/40 cursor-pointer transition-colors hover:bg-surface-overlay/50"
              @click="router.push(`/scans/${scan.id}`)"
            >
              <td class="px-5 py-3 text-gray-200">
                {{ scan.name || 'Untitled' }}
              </td>
              <td class="px-5 py-3 text-gray-400">
                {{ scan.target_name }}
              </td>
              <td class="px-5 py-3">
                <span
                  :class="[
                    'inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-semibold capitalize',
                    statusBadge(scan.status),
                  ]"
                >
                  <span
                    v-if="scan.status === 'running'"
                    class="h-1.5 w-1.5 rounded-full bg-blue-400 animate-pulse"
                  />
                  {{ scan.status }}
                </span>
              </td>
              <td class="px-5 py-3 text-right tabular-nums text-gray-300">
                {{ scan.host_count }}
              </td>
              <td class="px-5 py-3 text-right tabular-nums text-gray-300">
                {{ scan.port_count }}
              </td>
              <td class="px-5 py-3 text-gray-400 text-xs">
                {{ fmtDate(scan.created_at) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
