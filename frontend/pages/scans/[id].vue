<script setup lang="ts">
import { ArrowLeft, Clock, Server, Network } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const store = useScanStore()

const scanId = route.params.id as string
const loading = ref(true)
const error = ref<string | null>(null)

async function loadScan() {
  loading.value = true
  try {
    await store.fetchScanDetail(scanId)
  } catch {
    error.value = 'Failed to load scan'
  } finally {
    loading.value = false
  }
}

onMounted(loadScan)

const scan = computed(() => store.currentScan)
const isRunning = computed(() => scan.value?.status === 'running' || scan.value?.status === 'pending')
const isCompleted = computed(() => scan.value?.status === 'completed')
const isFailed = computed(() => scan.value?.status === 'failed')

const { connected, error: wsError, progress, connect, disconnect } = useScanSocket(scanId, {
  onCompleted() {
    loadScan()
  },
  onFailed(data) {
    error.value = data.error
  },
})

watch(isRunning, (running) => {
  if (running) {
    connect()
  } else {
    disconnect()
  }
}, { immediate: true })

onUnmounted(disconnect)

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
  return new Date(d).toLocaleString('en-IN', {
    month: 'short', day: 'numeric', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

function duration(): string {
  if (!scan.value?.started_at || !scan.value?.completed_at) return '\u2014'
  const ms = new Date(scan.value.completed_at).getTime() - new Date(scan.value.started_at).getTime()
  const secs = Math.floor(ms / 1000)
  if (secs < 60) return `${secs}s`
  const mins = Math.floor(secs / 60)
  return `${mins}m ${secs % 60}s`
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center gap-3">
      <button
        class="rounded-lg p-1.5 text-gray-400 hover:bg-surface-raised hover:text-gray-200 transition-colors"
        @click="router.push('/scans')"
      >
        <ArrowLeft class="h-5 w-5" />
      </button>
      <div v-if="scan" class="flex-1">
        <div class="flex items-center gap-3">
          <h2 class="text-lg font-semibold text-gray-100">
            {{ scan.name || 'Untitled Scan' }}
          </h2>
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
        </div>
        <p class="text-sm text-gray-500">{{ scan.target_name }}</p>
      </div>
    </div>

    <!-- Loading skeleton -->
    <template v-if="loading">
      <div class="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div
          v-for="i in 4"
          :key="i"
          class="rounded-xl border border-gray-800/60 bg-surface-raised p-4 animate-pulse"
        >
          <div class="h-3 w-12 rounded bg-gray-800" />
          <div class="mt-2 h-6 w-16 rounded bg-gray-800" />
        </div>
      </div>
      <CommonSkeletonLoader variant="row" :count="5" />
    </template>

    <template v-else-if="scan">
      <!-- Stats row -->
      <div class="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <Server class="h-3.5 w-3.5" />
            Hosts
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">{{ scan.host_count }}</p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <Network class="h-3.5 w-3.5" />
            Ports
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">{{ scan.port_count }}</p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <Clock class="h-3.5 w-3.5" />
            Started
          </div>
          <p class="mt-1 text-sm text-gray-200">{{ fmtDate(scan.started_at) }}</p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <Clock class="h-3.5 w-3.5" />
            Duration
          </div>
          <p class="mt-1 text-sm text-gray-200">{{ duration() }}</p>
        </div>
      </div>

      <!-- Running: show progress -->
      <ScanProgress
        v-if="isRunning"
        :progress="progress"
        :connected="connected"
        :error="wsError"
      />

      <!-- Failed -->
      <div
        v-if="isFailed"
        class="rounded-xl border border-red-500/20 bg-red-500/5 p-5"
      >
        <h3 class="text-sm font-medium text-red-400">Scan failed</h3>
        <p class="mt-1 text-sm text-gray-400">{{ scan.error_message || 'Unknown error' }}</p>
      </div>

      <!-- Completed: show hosts -->
      <ScanHostTable
        v-if="isCompleted && scan.hosts"
        :hosts="scan.hosts"
      />
    </template>

    <div v-else-if="error" class="rounded-xl border border-red-500/20 bg-red-500/5 p-5 text-sm text-red-400">
      {{ error }}
    </div>
  </div>
</template>
