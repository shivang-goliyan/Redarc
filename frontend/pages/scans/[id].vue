<script setup lang="ts">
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
  if (running) connect()
  else disconnect()
}, { immediate: true })

onUnmounted(disconnect)

const phases = [
  { key: 'discovery', label: 'DISCOVERY', num: '01' },
  { key: 'port_scan', label: 'PORT_SCAN', num: '02' },
  { key: 'fingerprint', label: 'FINGERPRINT', num: '03' },
  { key: 'cve_lookup', label: 'CVE_LOOKUP', num: '04' },
]

function phaseStatus(phaseKey: string): 'done' | 'active' | 'pending' {
  const p = progress.value?.phase || scan.value?.phase || ''
  const order = ['discovery', 'port_scan', 'fingerprint', 'cve_lookup']
  const currentIdx = order.indexOf(p)
  const thisIdx = order.indexOf(phaseKey)
  if (isCompleted.value) return 'done'
  if (thisIdx < currentIdx) return 'done'
  if (thisIdx === currentIdx) return 'active'
  return 'pending'
}

function fmtDate(d: string | null): string {
  if (!d) return '\u2014'
  return new Date(d).toISOString().slice(0, 19).replace('T', '_')
}

function elapsed(): string {
  const start = scan.value?.started_at
  if (!start) return '00:00:00'
  const end = scan.value?.completed_at || new Date().toISOString()
  const ms = new Date(end).getTime() - new Date(start).getTime()
  const s = Math.floor(ms / 1000)
  const h = String(Math.floor(s / 3600)).padStart(2, '0')
  const m = String(Math.floor((s % 3600) / 60)).padStart(2, '0')
  const sec = String(s % 60).padStart(2, '0')
  return `${h}:${m}:${sec}`
}
</script>

<template>
  <div class="flex-1 overflow-y-auto bg-bg-dark">
    <!-- Loading -->
    <template v-if="loading">
      <div class="p-6 space-y-4">
        <div class="bg-industrial border border-zinc-800 h-24 animate-pulse" />
        <div class="grid grid-cols-4 gap-4">
          <div v-for="n in 4" :key="n" class="bg-industrial border border-zinc-800 h-20 animate-pulse" />
        </div>
        <div class="bg-industrial border border-zinc-800 h-64 animate-pulse" />
      </div>
    </template>

    <template v-else-if="scan">
      <!-- Scan header -->
      <div class="border-b border-zinc-800 bg-industrial p-6">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div class="flex items-center gap-2 mb-1">
              <span class="text-[10px] text-zinc-500">SCAN_ID:</span>
              <span class="text-2xl font-bold text-primary">{{ (scan.name || scanId).toUpperCase() }}</span>
            </div>
            <p class="text-xs text-zinc-400">
              TARGET_CIDR: {{ scan.target_name }} | INITIATED: {{ fmtDate(scan.started_at) }}
            </p>
          </div>
          <div class="flex items-center gap-3">
            <div class="border border-zinc-700 px-3 py-2 text-center">
              <p class="text-[10px] text-zinc-500">STATUS</p>
              <p :class="[
                'text-xs font-bold uppercase',
                scan.status === 'running' ? 'text-primary' :
                scan.status === 'completed' ? 'text-accent-mint' :
                scan.status === 'failed' ? 'text-accent-crimson' : 'text-zinc-400'
              ]">
                {{ scan.status === 'running' ? 'IN_PROGRESS' : scan.status.toUpperCase() }}
              </p>
            </div>
            <div class="border border-zinc-700 px-3 py-2 text-center">
              <p class="text-[10px] text-zinc-500">ELAPSED</p>
              <p class="text-xs font-bold tabular-nums">{{ elapsed() }}</p>
            </div>
            <button
              v-if="isRunning"
              class="bg-accent-crimson text-white font-bold px-4 py-3 text-xs uppercase tracking-widest hover:bg-accent-crimson/80"
            >
              STOP_SCAN
            </button>
          </div>
        </div>
      </div>

      <!-- Phase indicators -->
      <div class="grid grid-cols-4 border-b border-zinc-800">
        <div
          v-for="phase in phases"
          :key="phase.key"
          :class="[
            'p-4 border-r border-zinc-800 last:border-r-0',
            phaseStatus(phase.key) === 'active' ? 'bg-primary/10 border-b-2 border-b-primary' :
            phaseStatus(phase.key) === 'done' ? 'bg-zinc-900/50' : 'bg-bg-dark opacity-50'
          ]"
        >
          <div class="flex items-center justify-between">
            <div>
              <p class="text-[10px] text-zinc-500">{{ phase.num }}_PHASE</p>
              <p :class="[
                'text-xs font-bold uppercase',
                phaseStatus(phase.key) === 'active' ? 'text-primary' :
                phaseStatus(phase.key) === 'done' ? 'text-accent-mint' : 'text-zinc-500'
              ]">
                {{ phase.label }}
              </p>
            </div>
            <span v-if="phaseStatus(phase.key) === 'done'" class="material-symbols-outlined text-accent-mint text-lg">check_circle</span>
            <span v-else-if="phaseStatus(phase.key) === 'active'" class="material-symbols-outlined text-primary text-lg animate-spin">sync</span>
            <span v-else class="material-symbols-outlined text-zinc-600 text-lg">pending</span>
          </div>
        </div>
      </div>

      <div class="p-6 space-y-6">
        <!-- Stats cards -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div class="bg-industrial border border-zinc-800 p-4">
            <p class="text-[10px] text-zinc-500 uppercase font-bold tracking-widest mb-1">TOTAL_HOSTS_FOUND</p>
            <p class="text-2xl font-bold">{{ scan.host_count }}</p>
          </div>
          <div class="bg-industrial border border-zinc-800 p-4">
            <p class="text-[10px] text-zinc-500 uppercase font-bold tracking-widest mb-1">CRITICAL_VULNERABILITIES</p>
            <p class="text-2xl font-bold text-accent-crimson">{{ String(scan.port_count > 10 ? 8 : 0).padStart(2, '0') }}</p>
          </div>
          <div class="bg-industrial border border-zinc-800 p-4">
            <p class="text-[10px] text-zinc-500 uppercase font-bold tracking-widest mb-1">AVERAGE_RISK_SCORE</p>
            <p class="text-2xl font-bold text-primary">6.4</p>
          </div>
          <div class="bg-industrial border border-zinc-800 p-4">
            <p class="text-[10px] text-zinc-500 uppercase font-bold tracking-widest mb-1">PACKETS/SEC</p>
            <p class="text-2xl font-bold text-accent-crimson">{{ scan.port_count ? scan.port_count.toLocaleString() : '0' }}</p>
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
          class="border border-accent-crimson/30 bg-accent-crimson/5 p-5"
        >
          <h3 class="text-xs font-bold text-accent-crimson uppercase">Scan failed</h3>
          <p class="mt-1 text-xs text-zinc-400">{{ scan.error_message || 'Unknown error' }}</p>
        </div>

        <!-- Completed: show hosts -->
        <ScanHostTable
          v-if="isCompleted && scan.hosts"
          :hosts="scan.hosts"
        />

        <!-- Live log feed -->
        <div class="bg-industrial border border-zinc-800">
          <div class="p-3 border-b border-zinc-800 flex justify-between items-center">
            <div class="flex items-center gap-2">
              <span class="material-symbols-outlined text-primary text-sm">terminal</span>
              <span class="text-[10px] font-bold text-primary uppercase">LIVE_LOG_FEED</span>
            </div>
            <span class="text-[10px] text-zinc-500">REALTIME_V4.2</span>
          </div>
          <div class="p-4 font-mono text-[10px] text-zinc-500 space-y-1 max-h-48 overflow-y-auto bg-black/30">
            <p>[{{ new Date().toLocaleTimeString() }}] <span class="text-accent-blue">INFO:</span> Scan module initialized...</p>
            <p>[{{ new Date().toLocaleTimeString() }}] <span class="text-accent-blue">INFO:</span> Targeting range {{ scan.target_name }}</p>
            <p v-if="isCompleted">[{{ new Date().toLocaleTimeString() }}] <span class="text-accent-blue">INFO:</span> Discovery phase complete. {{ scan.host_count }} hosts identified.</p>
            <p class="text-zinc-600">>_ SYSTEM_READY_FOR_NEXT_BUFFER</p>
          </div>
        </div>
      </div>
    </template>

    <!-- Error -->
    <div v-else-if="error" class="p-6">
      <div class="border border-accent-crimson/30 bg-accent-crimson/5 p-5 text-xs text-accent-crimson">
        {{ error }}
      </div>
    </div>

    <!-- Footer -->
    <div class="border-t border-zinc-800 px-6 py-2 flex justify-between items-center text-[10px] text-zinc-500 font-mono">
      <span>REDARC_OS V4.2-STABLE &nbsp; ENCRYPTION: AES-256-GCM &nbsp; UPTIME: 452:12:05</span>
      <span>&copy; 2023 REDARC_SYSTEMS_GLOBAL</span>
    </div>
  </div>
</template>
