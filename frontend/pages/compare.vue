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
  </div>
</template>
