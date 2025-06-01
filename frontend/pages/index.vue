<script setup lang="ts">
const store = useDashboardStore()
const loading = ref(true)

onMounted(async () => {
  try {
    await Promise.all([
      store.fetchSummary(),
      store.fetchRiskTrend(30),
      store.fetchTopHosts(50),
    ])
  } catch {
    // API might be down or no auth yet
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <DashboardSummaryCards :summary="store.summary" />

    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <DashboardRiskHeatmap :hosts="store.topHosts" />
      <DashboardRiskTrendChart :trend="store.riskTrend" />
    </div>

    <DashboardTopHostsTable :hosts="store.topHosts" />
  </div>
</template>
