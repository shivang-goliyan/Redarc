<script setup lang="ts">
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

function statusBadge(status: string): { text: string; cls: string; dot: boolean } {
  switch (status) {
    case 'running': return { text: 'RUNNING', cls: 'text-primary', dot: true }
    case 'completed': return { text: 'COMPLETED', cls: 'text-zinc-400', dot: false }
    case 'failed': return { text: 'FAILED_TIM', cls: 'text-accent-crimson', dot: false }
    default: return { text: 'PENDING', cls: 'text-zinc-500', dot: false }
  }
}

function fmtDate(d: string | null): string {
  if (!d) return '\u2014'
  const date = new Date(d)
  return date.toISOString().slice(0, 19).replace('T', ' ')
}

const activeCount = computed(() => store.scans.filter(s => s.status === 'running').length)
const completedCount = computed(() => store.total)
</script>

<template>
  <div class="flex flex-1 overflow-hidden">
    <!-- Sidebar -->
    <aside class="w-56 border-r border-zinc-800 bg-industrial hidden lg:flex flex-col justify-between shrink-0">
      <div class="flex flex-col">
        <div class="p-4 border-b border-zinc-800">
          <NuxtLink to="/" class="flex items-center gap-3 text-primary">
            <img src="/logo.svg" alt="REDARC" class="h-6 w-6" />
            <span class="text-lg font-bold tracking-tighter">REDARC</span>
          </NuxtLink>
          <p class="text-[10px] text-primary mt-1">V2.4.0_STABLE</p>
        </div>
        <nav class="flex flex-col gap-1 p-4">
          <NuxtLink to="/" class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors">
            <span class="material-symbols-outlined text-lg">dashboard</span>
            <span class="text-xs font-bold">DASHBOARD</span>
          </NuxtLink>
          <div class="flex items-center gap-3 px-3 py-2 bg-primary/10 border-l-2 border-primary">
            <span class="material-symbols-outlined text-primary text-lg">radar</span>
            <span class="text-xs font-bold text-primary">SCANS</span>
          </div>
          <NuxtLink to="/compare" class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors">
            <span class="material-symbols-outlined text-lg">target</span>
            <span class="text-xs font-bold">TARGETS</span>
          </NuxtLink>
          <div class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors cursor-pointer">
            <span class="material-symbols-outlined text-lg">description</span>
            <span class="text-xs font-bold">REPORTS</span>
          </div>
          <NuxtLink to="/settings" class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors">
            <span class="material-symbols-outlined text-lg">settings</span>
            <span class="text-xs font-bold">SETTINGS</span>
          </NuxtLink>
        </nav>
      </div>
      <div class="p-4 border-t border-zinc-800">
        <div class="flex items-center gap-3 p-2 bg-primary/5">
          <div class="w-8 h-8 bg-primary/20 flex items-center justify-center">
            <span class="material-symbols-outlined text-primary text-sm">person</span>
          </div>
          <div>
            <p class="text-xs font-bold">OPERATOR_01</p>
            <p class="text-[10px] text-primary">ACCESS_LEVEL: 04</p>
          </div>
        </div>
      </div>
    </aside>

    <!-- Main Content -->
    <div class="flex-1 overflow-y-auto bg-bg-dark">
      <!-- Top bar with stats -->
      <div class="border-b border-zinc-800 px-6 py-4 flex items-center gap-6">
        <h1 class="text-sm font-bold uppercase tracking-widest border-b-2 border-primary pb-1 text-primary">SCAN_LIST</h1>
        <div class="flex gap-6 text-[10px] text-zinc-400 font-bold">
          <span>ACTIVE: <span class="text-primary">{{ String(activeCount).padStart(2, '0') }}</span></span>
          <span>COMPLETED: <span class="text-white">{{ completedCount }}</span></span>
          <span class="hidden sm:inline">Uptime: 14D:12H:04M</span>
        </div>
      </div>

      <div class="p-6 space-y-6">
        <!-- Search + New Scan -->
        <div class="flex flex-wrap items-center gap-3">
          <div class="relative flex-1 min-w-[200px]">
            <span class="absolute left-3 top-1/2 -translate-y-1/2 material-symbols-outlined text-zinc-500 text-sm">search</span>
            <input
              v-model="searchQuery"
              type="text"
              placeholder="SEARCH_DATABASE_FOR_SCAN_ID..."
              class="w-full bg-industrial border border-zinc-800 py-3 pl-10 pr-3 text-xs text-slate-100 placeholder:text-zinc-600 focus:border-primary focus:ring-0 outline-none font-mono"
            />
          </div>
          <button
            class="flex items-center gap-2 bg-primary text-black font-bold px-6 py-3 text-xs uppercase tracking-widest hover:bg-primary/90 transition-colors"
            @click="router.push('/scans/new')"
          >
            + [ + ] NEW_SCAN
          </button>
          <select
            v-model="statusFilter"
            class="bg-industrial border border-zinc-800 px-3 py-3 text-xs text-zinc-300 focus:border-primary focus:ring-0 outline-none font-mono"
          >
            <option value="">ALL</option>
            <option v-for="s in statuses" :key="s" :value="s" class="uppercase">
              {{ s.toUpperCase() }}
            </option>
          </select>
        </div>

        <!-- Loading -->
        <div v-if="loading" class="bg-industrial border border-zinc-800 h-64 animate-pulse" />

        <!-- Empty -->
        <div
          v-else-if="!store.scans.length"
          class="border border-zinc-800 bg-industrial p-12 text-center"
        >
          <span class="material-symbols-outlined text-5xl text-zinc-700">radar</span>
          <h3 class="mt-4 text-xs font-bold text-zinc-300 uppercase tracking-widest">No scans found</h3>
          <p class="mt-2 text-[10px] text-zinc-500 uppercase">
            Initialize a scan to populate this list
          </p>
          <button
            class="mt-5 bg-primary text-black font-bold py-3 px-6 text-xs uppercase tracking-widest hover:bg-primary/90"
            @click="router.push('/scans/new')"
          >
            [ + ] NEW_SCAN
          </button>
        </div>

        <!-- Scan table -->
        <div v-else class="bg-industrial border border-zinc-800">
          <div class="overflow-x-auto">
            <table class="w-full text-left text-[11px] border-collapse">
              <thead>
                <tr class="bg-zinc-900 border-b border-zinc-800">
                  <th class="p-3 text-zinc-500 font-bold">NAME</th>
                  <th class="p-3 text-zinc-500 font-bold">TARGET_IP</th>
                  <th class="p-3 text-zinc-500 font-bold">STATUS</th>
                  <th class="p-3 text-zinc-500 font-bold text-right">HOST_COUNT</th>
                  <th class="p-3 text-zinc-500 font-bold">TIMESTAMP</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="scan in store.scans"
                  :key="scan.id"
                  class="border-b border-zinc-800 hover:bg-zinc-900/30 cursor-pointer transition-colors"
                  @click="router.push(`/scans/${scan.id}`)"
                >
                  <td class="p-3 text-primary font-bold">
                    {{ scan.name || 'UNTITLED' }}
                  </td>
                  <td class="p-3 text-zinc-300">
                    {{ scan.target_name }}
                  </td>
                  <td class="p-3">
                    <span class="flex items-center gap-2">
                      <span
                        :class="[
                          'w-2 h-2',
                          scan.status === 'running' ? 'bg-primary animate-pulse' :
                          scan.status === 'completed' ? 'bg-zinc-500' :
                          scan.status === 'failed' ? 'bg-accent-crimson' : 'bg-zinc-600'
                        ]"
                      />
                      <span :class="['font-bold uppercase', statusBadge(scan.status).cls]">
                        {{ statusBadge(scan.status).text }}
                      </span>
                    </span>
                  </td>
                  <td class="p-3 text-right tabular-nums text-zinc-300">
                    {{ String(scan.host_count).padStart(2, '0') }}
                  </td>
                  <td class="p-3 text-zinc-400">
                    {{ fmtDate(scan.created_at) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <!-- Pagination -->
          <div class="p-3 border-t border-zinc-800 flex justify-between items-center text-[10px]">
            <span class="text-zinc-500">
              SHOWING <span class="text-primary">{{ store.scans.length }}</span> OF {{ store.total }} ENTRIES
            </span>
            <div class="hidden sm:flex items-center gap-2 text-zinc-500 font-bold">
              <span>STATUS: <span class="text-primary underline">DB_SYNC_ACTIVE</span></span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
