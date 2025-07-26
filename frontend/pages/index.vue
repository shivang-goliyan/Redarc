<script setup lang="ts">
const store = useDashboardStore()
const router = useRouter()
const loading = ref(true)
const error = ref(false)

onMounted(async () => {
  try {
    await Promise.all([
      store.fetchSummary(),
      store.fetchRiskTrend(30),
      store.fetchTopHosts(50),
    ])
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
})

const isEmpty = computed(() => {
  return !loading.value && !error.value
    && !store.summary?.total_hosts
    && !store.topHosts.length
})
</script>

<template>
  <div class="flex flex-1 overflow-hidden">
    <!-- Sidebar -->
    <aside class="w-56 border-r border-zinc-800 bg-industrial hidden lg:flex flex-col p-4 justify-between shrink-0">
      <div class="flex flex-col gap-6">
        <div class="flex flex-col gap-1">
          <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest">System_Node</p>
          <div class="flex items-center gap-2">
            <div class="w-2 h-2 bg-primary"></div>
            <span class="text-sm font-bold">OPERATIONS_V2.4</span>
          </div>
        </div>
        <nav class="flex flex-col gap-1">
          <div class="flex items-center gap-3 px-3 py-2 bg-primary/10 border-l-2 border-primary">
            <span class="material-symbols-outlined text-primary text-lg">dashboard</span>
            <span class="text-xs font-bold text-primary">OVERVIEW</span>
          </div>
          <div class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors cursor-pointer">
            <span class="material-symbols-outlined text-lg">analytics</span>
            <span class="text-xs font-bold">MONITORING</span>
          </div>
          <div class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors cursor-pointer">
            <span class="material-symbols-outlined text-lg">security</span>
            <span class="text-xs font-bold">VAULT_ACCESS</span>
          </div>
          <div class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors cursor-pointer">
            <span class="material-symbols-outlined text-lg">history</span>
            <span class="text-xs font-bold">LOG_RECORDS</span>
          </div>
        </nav>
      </div>
      <div class="p-3 border border-zinc-800 bg-zinc-900/50">
        <div class="flex justify-between items-center mb-2">
          <span class="text-[10px] text-zinc-500 uppercase">Load_Status</span>
          <span class="text-[10px] text-primary">78%</span>
        </div>
        <div class="w-full h-1 bg-zinc-800">
          <div class="h-full bg-primary" style="width: 78%"></div>
        </div>
      </div>
    </aside>

    <!-- Main Content -->
    <div class="flex-1 overflow-y-auto bg-bg-dark p-6 space-y-6">
      <!-- Loading -->
      <template v-if="loading">
        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          <div v-for="n in 4" :key="n" class="bg-industrial border border-zinc-800 p-4 h-24 animate-pulse" />
        </div>
        <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div class="bg-industrial border border-zinc-800 h-72 animate-pulse" />
          <div class="bg-industrial border border-zinc-800 h-72 animate-pulse" />
        </div>
        <div class="bg-industrial border border-zinc-800 h-48 animate-pulse" />
      </template>

      <!-- Empty state -->
      <div
        v-else-if="isEmpty"
        class="flex flex-col items-center justify-center py-20"
      >
        <span class="material-symbols-outlined text-6xl text-zinc-700">radar</span>
        <h3 class="mt-4 text-sm font-bold text-zinc-300 uppercase tracking-widest">No scan data yet</h3>
        <p class="mt-2 max-w-sm text-center text-[10px] text-zinc-500 uppercase">
          Run your first scan to populate the operations dashboard
        </p>
        <button
          class="mt-6 bg-primary text-black font-bold py-3 px-6 text-xs uppercase tracking-widest hover:bg-primary/90 transition-colors"
          @click="router.push('/scans/new')"
        >
          [ + ] INITIALIZE_SCAN
        </button>
      </div>

      <!-- Error -->
      <div
        v-else-if="error"
        class="border border-accent-crimson/30 bg-accent-crimson/5 p-6 text-center"
      >
        <p class="text-xs text-accent-crimson uppercase font-bold">
          Failed to load dashboard data. Check that the backend is running.
        </p>
      </div>

      <!-- Loaded -->
      <template v-else>
        <DashboardSummaryCards :summary="store.summary" />

        <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <DashboardRiskHeatmap :hosts="store.topHosts" />
          <DashboardRiskTrendChart :trend="store.riskTrend" />
        </div>

        <DashboardTopHostsTable :hosts="store.topHosts" />
      </template>
    </div>
  </div>
</template>
