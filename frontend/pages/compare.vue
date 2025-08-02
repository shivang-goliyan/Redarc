<script setup lang="ts">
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
  return new Date(d).toISOString().slice(0, 19).replace('T', '_')
}
</script>

<template>
  <div class="flex flex-1 overflow-hidden">
    <!-- Sidebar -->
    <aside class="w-56 border-r border-zinc-800 bg-industrial hidden lg:flex flex-col shrink-0">
      <div class="p-4 border-b border-zinc-800">
        <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest">Active Session</p>
        <p class="text-xs font-bold text-primary">NODE_ALPHA_09 // ONLINE</p>
      </div>
      <div class="p-4 flex-1">
        <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-3">OPERATIONS</p>
        <nav class="flex flex-col gap-1">
          <div class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors cursor-pointer">
            <span class="material-symbols-outlined text-lg">history</span>
            <span class="text-xs font-bold">HISTORY</span>
          </div>
          <div class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors cursor-pointer">
            <span class="material-symbols-outlined text-lg">bar_chart</span>
            <span class="text-xs font-bold">METRICS</span>
          </div>
          <div class="flex items-center gap-3 px-3 py-2 bg-primary/10 border-l-2 border-primary">
            <span class="material-symbols-outlined text-primary text-lg">compare</span>
            <span class="text-xs font-bold text-primary">DIFF_ENGINE</span>
          </div>
          <div class="flex items-center gap-3 px-3 py-2 text-zinc-400 hover:bg-zinc-800 transition-colors cursor-pointer">
            <span class="material-symbols-outlined text-lg">bug_report</span>
            <span class="text-xs font-bold">CVE_ARCHIVE</span>
          </div>
        </nav>
      </div>
      <div class="p-4 border-t border-zinc-800 text-[10px] text-zinc-600">
        <p>SYSTEM_STATUS: STABLE</p>
        <p>MEM_USAGE: 42%</p>
        <p>THREAD_LOCK: NONE</p>
      </div>
    </aside>

    <!-- Main Content -->
    <div class="flex-1 overflow-y-auto bg-bg-dark">
      <div class="p-6 space-y-6">
        <!-- Header -->
        <div class="flex items-center gap-3">
          <h2 class="text-2xl font-bold text-slate-100 uppercase">SCAN_COMPARISON</h2>
          <span class="border border-zinc-600 px-2 py-0.5 text-[10px] font-bold text-zinc-400">MODE: ANALYTICAL</span>
        </div>
        <p class="text-[10px] text-zinc-500">ROOT://compare/baseline_vs_current</p>

        <!-- Scan selectors -->
        <div class="grid gap-4 sm:grid-cols-2">
          <div>
            <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">BASELINE_SCAN</p>
            <select
              v-model="selectedTarget"
              class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-xs text-zinc-300 font-mono focus:border-primary focus:ring-0 outline-none mb-2"
            >
              <option value="">Select target...</option>
              <option v-for="t in targetStore.targets" :key="t.id" :value="t.id">
                {{ t.name }}
              </option>
            </select>
            <select
              v-model="scanA"
              :disabled="!selectedTarget || loadingScans"
              class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-xs text-primary font-mono focus:border-primary focus:ring-0 outline-none disabled:opacity-40"
            >
              <option value="">Select scan...</option>
              <option v-for="s in targetScans" :key="s.id" :value="s.id" :disabled="s.id === scanB">
                {{ s.name || 'UNTITLED' }} &mdash; {{ fmtDate(s.created_at) }}
              </option>
            </select>
          </div>
          <div>
            <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">CURRENT_SCAN</p>
            <div class="h-[42px] mb-2"></div>
            <select
              v-model="scanB"
              :disabled="!selectedTarget || loadingScans"
              class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-xs text-primary font-mono focus:border-primary focus:ring-0 outline-none disabled:opacity-40"
            >
              <option value="">Select scan...</option>
              <option v-for="s in targetScans" :key="s.id" :value="s.id" :disabled="s.id === scanA">
                {{ s.name || 'UNTITLED' }} &mdash; {{ fmtDate(s.created_at) }} (LATEST)
              </option>
            </select>
          </div>
        </div>

        <button
          :disabled="!canCompare || loading"
          class="bg-primary hover:bg-primary/90 text-black font-bold py-3 px-6 text-xs uppercase tracking-widest transition-colors disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
          @click="runComparison"
        >
          <span class="material-symbols-outlined text-sm">compare</span>
          {{ loading ? 'COMPARING...' : 'RUN_COMPARISON' }}
        </button>

        <!-- Error -->
        <div v-if="error" class="border border-accent-crimson/30 bg-accent-crimson/5 p-4 text-xs text-accent-crimson">
          {{ error }}
        </div>

        <!-- Results -->
        <template v-if="comparison">
          <!-- Delta metrics -->
          <div>
            <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-3">DELTA_METRICS</p>
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div class="bg-industrial border border-zinc-800 p-4">
                <p class="text-[10px] text-zinc-500 mb-1">NEW_ENTRY_POINTS</p>
                <p class="text-2xl font-bold text-accent-mint">+{{ comparison.summary.ports_opened }}</p>
                <p class="text-[10px] text-accent-mint">NEW_PORTS</p>
              </div>
              <div class="bg-industrial border border-zinc-800 p-4">
                <p class="text-[10px] text-zinc-500 mb-1">VULNERABILITY_DELTA</p>
                <p class="text-2xl font-bold text-accent-blue">{{ comparison.summary.resolved_cves > 0 ? '-' : '+' }}{{ comparison.summary.resolved_cves || comparison.summary.new_cves }}</p>
                <p class="text-[10px] text-accent-blue">CVE_{{ comparison.summary.resolved_cves > 0 ? 'REMOVED' : 'ADDED' }}</p>
              </div>
              <div class="bg-industrial border border-zinc-800 p-4">
                <p class="text-[10px] text-zinc-500 mb-1">THREAT_SURFACE</p>
                <p :class="['text-2xl font-bold', comparison.summary.risk_delta > 0 ? 'text-accent-crimson' : 'text-accent-mint']">
                  {{ comparison.summary.risk_delta > 0 ? '+' : '' }}{{ comparison.summary.risk_delta }}%
                </p>
                <p :class="['text-[10px]', comparison.summary.risk_delta > 0 ? 'text-accent-crimson' : 'text-accent-mint']">RISK_DELTA</p>
              </div>
              <div class="bg-industrial border border-zinc-800 p-4">
                <p class="text-[10px] text-zinc-500 mb-1">HOST_RETENTION</p>
                <p class="text-2xl font-bold text-accent-mint">100%</p>
                <p class="text-[10px] text-accent-mint">STABLE</p>
              </div>
            </div>
          </div>

          <!-- Host diff view -->
          <div>
            <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-3">HOST_DIFF_VIEW</p>
            <div v-if="comparison.changes.length" class="bg-industrial border border-zinc-800">
              <table class="w-full text-left text-[11px] border-collapse">
                <thead>
                  <tr class="bg-zinc-900 border-b border-zinc-800">
                    <th class="p-3 text-zinc-500 font-bold">HOST ADDRESS</th>
                    <th class="p-3 text-zinc-500 font-bold">COMPONENT</th>
                    <th class="p-3 text-zinc-500 font-bold">VERSION TRANSITION</th>
                    <th class="p-3 text-zinc-500 font-bold text-right">STATUS</th>
                  </tr>
                </thead>
                <tbody>
                  <template v-for="host in comparison.changes" :key="host.host_id">
                    <tr
                      v-for="v in host.version_changes"
                      :key="`ver-${v.port}-${v.protocol}`"
                      class="border-b border-zinc-800 hover:bg-zinc-900/30"
                    >
                      <td class="p-3 text-zinc-300 font-mono font-bold">{{ host.ip_address }}</td>
                      <td class="p-3 text-zinc-400">{{ v.service || `Port ${v.port}` }}</td>
                      <td class="p-3">
                        <span class="text-accent-mint">{{ v.old_version || '?' }}</span>
                        <span class="text-zinc-500 mx-2">-></span>
                        <span class="text-accent-mint">{{ v.new_version || '?' }}</span>
                      </td>
                      <td class="p-3 text-right">
                        <span class="border border-zinc-600 px-2 py-0.5 text-zinc-300 text-[10px]">PATCHED</span>
                      </td>
                    </tr>
                    <tr
                      v-for="cve in host.new_cves"
                      :key="`new-${cve}`"
                      class="border-b border-zinc-800 hover:bg-zinc-900/30"
                    >
                      <td class="p-3 text-zinc-300 font-mono font-bold">{{ host.ip_address }}</td>
                      <td class="p-3 text-accent-crimson font-bold">{{ cve }}</td>
                      <td class="p-3 text-zinc-500 italic">New vulnerability</td>
                      <td class="p-3 text-right">
                        <span class="border border-accent-crimson/50 text-accent-crimson px-2 py-0.5 text-[10px]">VULNERABLE</span>
                      </td>
                    </tr>
                  </template>
                </tbody>
              </table>
            </div>
            <div v-else class="bg-industrial border border-zinc-800 p-8 text-center">
              <span class="material-symbols-outlined text-4xl text-zinc-700">verified</span>
              <p class="mt-2 text-xs text-zinc-400 uppercase">No differences found between scans</p>
            </div>
          </div>

          <!-- Generate report button -->
          <div class="flex justify-end">
            <button class="bg-primary hover:bg-primary/90 text-black font-bold py-3 px-6 text-xs uppercase tracking-widest">
              GENERATE_DIFF_REPORT.PDF
            </button>
          </div>
        </template>

        <!-- No comparison yet -->
        <div
          v-if="!comparison && !loading && !error"
          class="border border-zinc-800 bg-industrial p-12 text-center"
        >
          <span class="material-symbols-outlined text-5xl text-zinc-700">compare</span>
          <p class="mt-3 text-xs text-zinc-400 uppercase tracking-widest">
            Select a target and two completed scans to run differential analysis
          </p>
        </div>
      </div>

      <!-- Footer -->
      <div class="border-t border-zinc-800 px-6 py-2 flex justify-between items-center text-[10px] text-zinc-500 font-mono">
        <div class="flex gap-4">
          <span class="text-primary">READY_TO_EXPORT</span>
          <span class="flex items-center gap-1"><span class="w-1.5 h-1.5 bg-zinc-500 rounded-full"></span> SYSTEM_LIVE</span>
        </div>
        <div class="flex gap-4">
          <span>LATENCY: 14MS</span>
          <span>ENC: AES-256-GCM</span>
        </div>
      </div>
    </div>
  </div>
</template>
