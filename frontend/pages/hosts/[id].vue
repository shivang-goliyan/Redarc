<script setup lang="ts">
const route = useRoute()
const router = useRouter()
const store = useHostStore()

const hostId = route.params.id as string
const loading = ref(true)
const error = ref(false)
const activeTab = ref<'ports' | 'cves' | 'history'>('ports')

onMounted(async () => {
  try {
    await Promise.all([
      store.fetchHost(hostId),
      store.fetchPorts(hostId),
      store.fetchCVEs(hostId),
      store.fetchRiskHistory(hostId),
    ])
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
})

const host = computed(() => store.host)
const riskScore = computed(() => host.value?.latest_risk_score ?? null)
const score = computed(() => riskScore.value?.score ?? null)

const exposureOptions = ['internet', 'internal', 'unknown']

async function updateExposure(e: Event) {
  const val = (e.target as HTMLSelectElement).value
  await store.updateHost(hostId, { exposure: val })
}

async function updateSensitivity(e: Event) {
  const val = parseFloat((e.target as HTMLInputElement).value)
  await store.updateHost(hostId, { data_sensitivity: val })
}

const tabs = [
  { key: 'ports' as const, label: 'PORTS' },
  { key: 'cves' as const, label: 'CVES' },
  { key: 'history' as const, label: 'HISTORY' },
]
</script>

<template>
  <div class="flex-1 overflow-y-auto bg-bg-dark">
    <!-- Loading -->
    <template v-if="loading">
      <div class="p-6 space-y-4">
        <div class="bg-industrial border border-zinc-800 h-40 animate-pulse" />
        <div class="grid grid-cols-3 gap-4">
          <div v-for="n in 3" :key="n" class="bg-industrial border border-zinc-800 h-32 animate-pulse" />
        </div>
        <div class="bg-industrial border border-zinc-800 h-64 animate-pulse" />
      </div>
    </template>

    <!-- Error -->
    <div v-else-if="error" class="p-6">
      <div class="border border-accent-crimson/30 bg-accent-crimson/5 p-6 text-center text-xs text-accent-crimson uppercase">
        Failed to load host data
      </div>
    </div>

    <template v-else-if="host">
      <!-- Host header -->
      <div class="bg-industrial border-b border-zinc-800 p-6">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div class="flex items-center gap-3 mb-2">
              <span class="bg-primary text-black text-[10px] font-bold px-2 py-0.5 uppercase">PRODUCTION</span>
              <span class="text-[10px] text-zinc-500">REGION: US-EAST-1</span>
            </div>
            <h1 class="text-4xl font-bold text-primary tabular-nums">{{ host.ip_address }}</h1>
            <p class="text-sm font-bold text-zinc-400 mt-1">
              {{ host.hostname || 'UNKNOWN' }}
              <span class="text-zinc-600">&nbsp;// DEPLOYED: {{ host.first_seen ? new Date(host.first_seen).toISOString().slice(0, 10) : 'N/A' }}</span>
            </p>
          </div>
          <div class="flex items-center gap-4">
            <div class="text-right">
              <p class="text-[10px] text-zinc-500">SYSTEM INTEGRITY</p>
              <p class="text-lg font-bold">{{ score !== null ? (100 - score).toFixed(1) + '%' : '\u2014' }}</p>
            </div>
            <div class="text-right">
              <p class="text-[10px] text-zinc-500">UPTIME</p>
              <p class="text-lg font-bold">142D 04H</p>
            </div>
            <div class="flex gap-2">
              <button class="border border-zinc-600 bg-zinc-900 text-zinc-300 font-bold px-4 py-2 text-[10px] uppercase hover:bg-zinc-800">
                RUN_FULL_SCAN
              </button>
              <button class="border border-zinc-600 bg-zinc-900 text-zinc-300 font-bold px-4 py-2 text-[10px] uppercase hover:bg-zinc-800">
                ISOLATION_MODE
              </button>
            </div>
          </div>
        </div>
      </div>

      <div class="p-6 space-y-6">
        <!-- Risk engine + network traffic -->
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <!-- Risk Engine: Bayesian Factor -->
          <div class="lg:col-span-2 bg-industrial border border-zinc-800 p-6">
            <div class="flex items-center justify-between mb-4">
              <div class="flex items-center gap-2">
                <span class="material-symbols-outlined text-primary">analytics</span>
                <h3 class="text-sm font-bold uppercase">RISK ENGINE: BAYESIAN FACTOR</h3>
              </div>
              <span class="text-[10px] text-zinc-500">
                REALTIME_CALCULATION: {{ score !== null ? score.toFixed(3) : '0.000' }} / 10.0
              </span>
            </div>

            <HostRiskBreakdown v-if="riskScore" :risk-score="riskScore" />
          </div>

          <!-- Network Traffic -->
          <div class="bg-industrial border border-zinc-800 p-6 space-y-4">
            <h3 class="text-sm font-bold uppercase text-zinc-300">NETWORK_TRAFFIC</h3>
            <div class="space-y-4">
              <div>
                <div class="flex justify-between text-[10px] mb-1">
                  <span class="text-zinc-500">INBOUND</span>
                  <span class="text-primary font-bold">1.2 GB/s</span>
                </div>
                <div class="h-1 bg-zinc-800"><div class="h-full bg-primary w-3/4"></div></div>
              </div>
              <div>
                <div class="flex justify-between text-[10px] mb-1">
                  <span class="text-zinc-500">OUTBOUND</span>
                  <span class="text-accent-blue font-bold">420 MB/s</span>
                </div>
                <div class="h-1 bg-zinc-800"><div class="h-full bg-accent-blue w-1/3"></div></div>
              </div>
              <div>
                <div class="flex justify-between text-[10px] mb-1">
                  <span class="text-zinc-500">CPU USAGE</span>
                  <span class="text-zinc-300 font-bold">12%</span>
                </div>
                <div class="h-1 bg-zinc-800"><div class="h-full bg-accent-crimson w-[12%]"></div></div>
              </div>
              <div>
                <div class="flex justify-between text-[10px] mb-1">
                  <span class="text-zinc-500">LATENCY</span>
                  <span class="text-accent-mint font-bold">4ms</span>
                </div>
                <div class="h-1 bg-zinc-800"><div class="h-full bg-accent-mint w-[5%]"></div></div>
              </div>
            </div>
          </div>
        </div>

        <!-- Tabbed content -->
        <div class="bg-industrial border border-zinc-800">
          <div class="flex border-b border-zinc-800">
            <button
              v-for="tab in tabs"
              :key="tab.key"
              :class="[
                'px-6 py-3 text-xs font-bold transition-colors uppercase tracking-widest',
                activeTab === tab.key
                  ? 'text-primary border-b-2 border-primary'
                  : 'text-zinc-400 hover:text-primary',
              ]"
              @click="activeTab = tab.key"
            >
              {{ tab.label }}
              <span v-if="tab.key === 'cves'" class="ml-1 text-zinc-600">({{ store.cves.length }})</span>
            </button>
          </div>

          <HostPortTable v-if="activeTab === 'ports'" :ports="store.ports" />
          <HostCveTable v-if="activeTab === 'cves'" :cves="store.cves" />
          <div v-if="activeTab === 'history'" class="p-5">
            <HostRiskHistoryChart :history="store.riskHistory" />
          </div>
        </div>
      </div>

      <!-- Footer -->
      <div class="border-t border-zinc-800 px-6 py-2 flex flex-wrap justify-between items-center text-[10px] text-zinc-500 font-mono gap-4">
        <div class="flex items-center gap-4">
          <span class="flex items-center gap-1">
            <span class="w-1.5 h-1.5 rounded-full bg-primary"></span> AGENT_ONLINE
          </span>
          <span>ENC_STATUS: AES_256_GCM</span>
          <span class="text-primary">SYNCING_NODE_METRICS...</span>
        </div>
        <span>SYSTEM_LOC: [40.7128&deg; N, 74.0060&deg; E]</span>
      </div>
    </template>
  </div>
</template>
