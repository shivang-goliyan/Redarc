<script setup lang="ts">
import { Radar } from 'lucide-vue-next'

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
  <div class="space-y-6">
    <!-- Loading skeletons -->
    <template v-if="loading">
      <CommonSkeletonLoader variant="card" />
      <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <CommonSkeletonLoader variant="chart" />
        <CommonSkeletonLoader variant="chart" />
      </div>
      <CommonSkeletonLoader variant="row" :count="6" />
    </template>

    <!-- Empty state -->
    <div
      v-else-if="isEmpty"
      class="flex flex-col items-center justify-center py-20"
    >
      <Radar class="h-16 w-16 text-gray-700" />
      <h3 class="mt-4 text-lg font-medium text-gray-300">No scan data yet</h3>
      <p class="mt-2 max-w-sm text-center text-sm text-gray-500">
        Run your first scan to start seeing risk scores, trends, and host intelligence on this dashboard.
      </p>
      <button
        class="mt-6 flex items-center gap-2 rounded-lg bg-accent px-5 py-2.5 text-sm font-medium text-white hover:bg-accent-hover transition-colors"
        @click="router.push('/scans/new')"
      >
        <Radar class="h-4 w-4" />
        Start a Scan
      </button>
    </div>

    <!-- Error -->
    <div
      v-else-if="error"
      class="rounded-xl border border-red-500/20 bg-red-500/5 p-6 text-center"
    >
      <p class="text-sm text-red-400">Failed to load dashboard data. Check that the backend is running.</p>
    </div>

    <!-- Loaded -->
    <template v-else>
      <DashboardSummaryCards :summary="store.summary" />

      <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <DashboardRiskHeatmap :hosts="store.topHosts" />
        <DashboardRiskTrendChart :trend="store.riskTrend" />
      </div>

      <DashboardTopHostsTable :hosts="store.topHosts" />
    </template>
  </div>
</template>
