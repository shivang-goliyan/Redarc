<script setup lang="ts">
import {
  GitCompareArrows,
  Plus,
  Minus,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  ArrowUpRight,
  ArrowDownRight,
  Server,
  Bug,
  TrendingUp,
  TrendingDown,
} from 'lucide-vue-next'
import type { Scan, ScanComparison } from '~/types'

const scanStore = useScanStore()
const targetStore = useTargetStore()
const router = useRouter()

const selectedTarget = ref('')
const scanA = ref('')
const scanB = ref('')
const loading = ref(false)
const error = ref<string | null>(null)
const comparison = ref<ScanComparison | null>(null)

const targetScans = ref<Scan[]>([])
const loadingScans = ref(false)

onMounted(() => {
  targetStore.fetchTargets()
})

watch(selectedTarget, async (id) => {
  scanA.value = ''
  scanB.value = ''
  comparison.value = null
  if (!id) {
    targetScans.value = []
    return
  }
  loadingScans.value = true
  try {
    await scanStore.fetchScans({ target: id, status: 'completed' })
    targetScans.value = [...scanStore.scans]
  } finally {
    loadingScans.value = false
  }
})

const canCompare = computed(() => scanA.value && scanB.value && scanA.value !== scanB.value)

async function runComparison() {
  if (!canCompare.value) return
  loading.value = true
  error.value = null
  try {
    comparison.value = await scanStore.fetchComparison(scanA.value, scanB.value)
  } catch (e: any) {
    error.value = e?.data?.detail || 'Comparison failed'
    comparison.value = null
  } finally {
    loading.value = false
  }
}

function fmtDate(d: string | null): string {
  if (!d) return '\u2014'
  return new Date(d).toLocaleDateString('en-IN', {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

function riskDeltaColor(delta: number): string {
  if (delta > 0) return 'text-risk-critical'
  if (delta < 0) return 'text-risk-low'
  return 'text-gray-400'
}

function riskDeltaBg(delta: number): string {
  if (delta > 0) return 'bg-risk-critical/10 border-risk-critical/20'
  if (delta < 0) return 'bg-risk-low/10 border-risk-low/20'
  return 'bg-gray-800/30 border-gray-700/40'
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center gap-3">
      <GitCompareArrows class="h-6 w-6 text-accent" />
      <h2 class="text-lg font-semibold text-gray-100">Compare Scans</h2>
    </div>

    <!-- Selector panel -->
    <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-5 space-y-4">
      <div class="grid gap-4 sm:grid-cols-3">
        <div>
          <label class="mb-1.5 block text-xs font-medium text-gray-500">Target</label>
          <select
            v-model="selectedTarget"
            class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 focus:border-accent focus:outline-none"
          >
            <option value="">Select target...</option>
            <option
              v-for="t in targetStore.targets"
              :key="t.id"
              :value="t.id"
            >
              {{ t.name }}
            </option>
          </select>
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-medium text-gray-500">Scan A (baseline)</label>
          <select
            v-model="scanA"
            :disabled="!selectedTarget || loadingScans"
            class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 focus:border-accent focus:outline-none disabled:opacity-40"
          >
            <option value="">Select scan...</option>
            <option
              v-for="s in targetScans"
              :key="s.id"
              :value="s.id"
              :disabled="s.id === scanB"
            >
              {{ s.name || 'Untitled' }} &mdash; {{ fmtDate(s.created_at) }}
            </option>
          </select>
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-medium text-gray-500">Scan B (latest)</label>
          <select
            v-model="scanB"
            :disabled="!selectedTarget || loadingScans"
            class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 focus:border-accent focus:outline-none disabled:opacity-40"
          >
            <option value="">Select scan...</option>
            <option
              v-for="s in targetScans"
              :key="s.id"
              :value="s.id"
              :disabled="s.id === scanA"
            >
              {{ s.name || 'Untitled' }} &mdash; {{ fmtDate(s.created_at) }}
            </option>
          </select>
        </div>
      </div>

      <div class="flex items-center gap-3">
        <button
          :disabled="!canCompare || loading"
          class="flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-accent-hover disabled:opacity-40 disabled:cursor-not-allowed"
          @click="runComparison"
        >
          <GitCompareArrows class="h-4 w-4" />
          Compare
        </button>
        <span v-if="loading" class="flex items-center gap-2 text-sm text-gray-500">
          <span class="h-4 w-4 animate-spin rounded-full border-2 border-gray-600 border-t-accent" />
          Comparing...
        </span>
      </div>
    </div>

    <!-- Error -->
    <div
      v-if="error"
      class="rounded-xl border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-400"
    >
      {{ error }}
    </div>

    <!-- Results -->
    <template v-if="comparison">
      <!-- Summary bar -->
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-1.5 text-xs text-gray-500">
            <Plus class="h-3.5 w-3.5 text-risk-critical" />
            Hosts added
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">
            {{ comparison.summary.hosts_added }}
          </p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-1.5 text-xs text-gray-500">
            <Minus class="h-3.5 w-3.5 text-risk-low" />
            Hosts removed
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">
            {{ comparison.summary.hosts_removed }}
          </p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-1.5 text-xs text-gray-500">
            <ArrowUpRight class="h-3.5 w-3.5 text-risk-critical" />
            Ports opened
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">
            {{ comparison.summary.ports_opened }}
          </p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-1.5 text-xs text-gray-500">
            <ArrowDownRight class="h-3.5 w-3.5 text-risk-low" />
            Ports closed
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">
            {{ comparison.summary.ports_closed }}
          </p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-1.5 text-xs text-gray-500">
            <Bug class="h-3.5 w-3.5 text-risk-critical" />
            New CVEs
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">
            {{ comparison.summary.new_cves }}
          </p>
        </div>
        <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-4">
          <div class="flex items-center gap-1.5 text-xs text-gray-500">
            <ShieldCheck class="h-3.5 w-3.5 text-risk-low" />
            Resolved CVEs
          </div>
          <p class="mt-1 text-xl font-semibold tabular-nums text-gray-100">
            {{ comparison.summary.resolved_cves }}
          </p>
        </div>

        <!-- Risk delta -->
        <div
          :class="[
            'rounded-xl border p-4',
            riskDeltaBg(comparison.summary.risk_delta),
          ]"
        >
          <div class="flex items-center gap-1.5 text-xs text-gray-500">
            <component
              :is="comparison.summary.risk_delta > 0 ? TrendingUp : TrendingDown"
              class="h-3.5 w-3.5"
              :class="riskDeltaColor(comparison.summary.risk_delta)"
            />
            Risk delta
          </div>
          <p
            :class="[
              'mt-1 text-2xl font-bold tabular-nums',
              riskDeltaColor(comparison.summary.risk_delta),
            ]"
          >
            {{ comparison.summary.risk_delta > 0 ? '+' : '' }}{{ comparison.summary.risk_delta }}
          </p>
        </div>
      </div>

      <!-- Hosts added -->
      <div v-if="comparison.hosts_added.length" class="rounded-xl border border-gray-800/60 bg-surface-raised">
        <div class="px-5 py-4 flex items-center gap-2">
          <Plus class="h-4 w-4 text-risk-critical" />
          <h3 class="text-sm font-medium text-gray-300">New Hosts</h3>
          <span class="text-xs text-gray-600">({{ comparison.hosts_added.length }})</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-t border-gray-800/60 text-left text-xs text-gray-500">
                <th class="px-5 py-2.5 font-medium">IP Address</th>
                <th class="px-5 py-2.5 font-medium">Hostname</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="h in comparison.hosts_added"
                :key="h.host_id"
                class="border-t border-gray-800/40 cursor-pointer transition-colors hover:bg-surface-overlay/50"
                @click="router.push(`/hosts/${h.host_id}`)"
              >
                <td class="px-5 py-3 font-mono text-risk-critical">{{ h.ip_address }}</td>
                <td class="px-5 py-3 text-gray-400">{{ h.hostname || '\u2014' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Hosts removed -->
      <div v-if="comparison.hosts_removed.length" class="rounded-xl border border-gray-800/60 bg-surface-raised">
        <div class="px-5 py-4 flex items-center gap-2">
          <Minus class="h-4 w-4 text-risk-low" />
          <h3 class="text-sm font-medium text-gray-300">Removed Hosts</h3>
          <span class="text-xs text-gray-600">({{ comparison.hosts_removed.length }})</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-t border-gray-800/60 text-left text-xs text-gray-500">
                <th class="px-5 py-2.5 font-medium">IP Address</th>
                <th class="px-5 py-2.5 font-medium">Hostname</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="h in comparison.hosts_removed"
                :key="h.host_id"
                class="border-t border-gray-800/40"
              >
                <td class="px-5 py-3 font-mono text-gray-500 line-through">{{ h.ip_address }}</td>
                <td class="px-5 py-3 text-gray-600 line-through">{{ h.hostname || '\u2014' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>
