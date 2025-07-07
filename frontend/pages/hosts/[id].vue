<script setup lang="ts">
import { ArrowLeft, Globe, Shield, Server } from 'lucide-vue-next'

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

function riskColor(s: number | null): string {
  if (s === null) return 'text-gray-500'
  if (s >= 75) return 'text-risk-critical'
  if (s >= 50) return 'text-risk-high'
  if (s >= 25) return 'text-risk-medium'
  return 'text-risk-low'
}

function riskBg(s: number | null): string {
  if (s === null) return 'bg-gray-800'
  if (s >= 75) return 'bg-risk-critical/10'
  if (s >= 50) return 'bg-risk-high/10'
  if (s >= 25) return 'bg-risk-medium/10'
  return 'bg-risk-low/10'
}

function exposureBadge(e: string): string {
  if (e === 'internet') return 'bg-red-500/15 text-red-400'
  if (e === 'internal') return 'bg-emerald-500/15 text-emerald-400'
  return 'bg-gray-500/15 text-gray-400'
}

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
  { key: 'ports' as const, label: 'Ports' },
  { key: 'cves' as const, label: 'CVEs' },
  { key: 'history' as const, label: 'Risk History' },
]
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center gap-3">
      <button
        class="rounded-lg p-1.5 text-gray-400 hover:bg-surface-raised hover:text-gray-200 transition-colors"
        @click="router.back()"
      >
        <ArrowLeft class="h-5 w-5" />
      </button>
      <div v-if="host" class="flex-1">
        <h2 class="text-lg font-semibold text-gray-100 font-mono">{{ host.ip_address }}</h2>
        <p class="text-sm text-gray-500">{{ host.hostname || 'No hostname' }}</p>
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
          <div class="h-3 w-16 rounded bg-gray-800" />
          <div class="mt-3 h-8 w-20 rounded bg-gray-800" />
        </div>
      </div>
      <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <CommonSkeletonLoader variant="chart" />
        <CommonSkeletonLoader variant="chart" />
      </div>
      <CommonSkeletonLoader variant="row" :count="4" />
    </template>

    <!-- Error -->
    <div
      v-else-if="error"
      class="rounded-xl border border-red-500/20 bg-red-500/5 p-6 text-center text-sm text-red-400"
    >
      Failed to load host data. It may have been removed or the backend is unreachable.
    </div>

    <template v-else-if="host">
      <!-- Header cards -->
      <div class="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div :class="['rounded-xl border border-gray-800/60 p-4', riskBg(score)]">
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <Shield class="h-3.5 w-3.5" />
            Risk Score
          </div>
          <p :class="['mt-1 text-3xl font-bold tabular-nums', riskColor(score)]">
            {{ score !== null ? score.toFixed(1) : '\u2014' }}
          </p>
        </div>

        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <Globe class="h-3.5 w-3.5" />
            Exposure
          </div>
          <span
            :class="[
              'mt-2 inline-block rounded-md px-2 py-0.5 text-xs font-semibold capitalize',
              exposureBadge(host.exposure),
            ]"
          >
            {{ host.exposure }}
          </span>
        </div>

        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-2 text-xs text-gray-500">
            <Server class="h-3.5 w-3.5" />
            OS
          </div>
          <p class="mt-1 text-sm text-gray-200 truncate">{{ host.os_guess || 'Unknown' }}</p>
        </div>

        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="text-xs text-gray-500">Sensitivity</div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-200">
            {{ (host.data_sensitivity * 100).toFixed(0) }}%
          </p>
        </div>
      </div>

      <!-- Risk breakdown -->
      <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <HostRiskBreakdown
          v-if="riskScore"
          :risk-score="riskScore"
        />

        <!-- Editable fields -->
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-5 space-y-4">
          <h3 class="text-sm font-medium text-gray-400">Configuration</h3>

          <div>
            <label class="mb-1.5 block text-xs text-gray-500">Exposure Level</label>
            <select
              :value="host.exposure"
              class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 focus:border-accent focus:outline-none"
              @change="updateExposure"
            >
              <option v-for="opt in exposureOptions" :key="opt" :value="opt" class="capitalize">
                {{ opt }}
              </option>
            </select>
          </div>

          <div>
            <label class="mb-1.5 block text-xs text-gray-500">
              Data Sensitivity
              <span class="ml-1 font-mono text-gray-400">{{ (host.data_sensitivity * 100).toFixed(0) }}%</span>
            </label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              :value="host.data_sensitivity"
              class="w-full accent-accent"
              @change="updateSensitivity"
            />
          </div>
        </div>
      </div>

      <!-- Tabbed content -->
      <div class="rounded-xl border border-gray-800/60 bg-surface-raised">
        <div class="flex border-b border-gray-800/60">
          <button
            v-for="tab in tabs"
            :key="tab.key"
            :class="[
              'px-5 py-3 text-sm transition-colors',
              activeTab === tab.key
                ? 'border-b-2 border-accent text-accent'
                : 'text-gray-400 hover:text-gray-200',
            ]"
            @click="activeTab = tab.key"
          >
            {{ tab.label }}
            <span
              v-if="tab.key === 'ports'"
              class="ml-1 text-xs text-gray-600"
            >({{ store.ports.length }})</span>
            <span
              v-if="tab.key === 'cves'"
              class="ml-1 text-xs text-gray-600"
            >({{ store.cves.length }})</span>
          </button>
        </div>

        <HostPortTable v-if="activeTab === 'ports'" :ports="store.ports" />
        <HostCveTable v-if="activeTab === 'cves'" :cves="store.cves" />
        <div v-if="activeTab === 'history'" class="p-5">
          <HostRiskHistoryChart :history="store.riskHistory" />
        </div>
      </div>
    </template>
  </div>
</template>
