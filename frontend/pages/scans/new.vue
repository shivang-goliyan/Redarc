<script setup lang="ts">
import { ChevronDown } from 'lucide-vue-next'

const router = useRouter()
const scanStore = useScanStore()
const targetStore = useTargetStore()

const mode = ref<'existing' | 'new'>('existing')
const selectedTarget = ref('')
const scanName = ref('')
const submitting = ref(false)
const error = ref<string | null>(null)

const newName = ref('')
const newTarget = ref('')
const newPortRange = ref('1-1024')

const fieldErrors = reactive<Record<string, string>>({})

onMounted(() => {
  targetStore.fetchTargets()
})

function validateFields(): boolean {
  // clear previous
  Object.keys(fieldErrors).forEach((k) => delete fieldErrors[k])

  if (mode.value === 'new') {
    if (!newName.value.trim()) {
      fieldErrors.newName = 'Name is required'
    }
    if (!newTarget.value.trim()) {
      fieldErrors.newTarget = 'Target is required'
    } else {
      const t = newTarget.value.trim()
      const ipv4 = /^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(\/\d{1,2})?$/
      const hostname = /^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$/
      if (!ipv4.test(t) && !hostname.test(t)) {
        fieldErrors.newTarget = 'Enter a valid IP, CIDR range, or hostname'
      }
    }
    if (newPortRange.value.trim() && !/^\d+(-\d+)?(,\d+(-\d+)?)*$/.test(newPortRange.value.trim())) {
      fieldErrors.newPortRange = 'Invalid port range (e.g. 1-1024 or 80,443)'
    }
  } else {
    if (!selectedTarget.value) {
      fieldErrors.selectedTarget = 'Select a target'
    }
  }

  return Object.keys(fieldErrors).length === 0
}

async function submit() {
  error.value = null

  if (!validateFields()) return

  submitting.value = true

  try {
    let targetId = selectedTarget.value

    if (mode.value === 'new') {
      const created = await targetStore.createTarget({
        name: newName.value.trim(),
        target: newTarget.value.trim(),
        port_range: newPortRange.value || undefined,
      })
      targetId = created.id
    }

    const scan = await scanStore.createScan({
      target: targetId,
      name: scanName.value.trim() || undefined,
    })

    router.push(`/scans/${scan.id}`)
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : 'Something went wrong'
    error.value = msg
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-xl space-y-6">
    <div>
      <h2 class="text-lg font-semibold text-gray-100">New Scan</h2>
      <p class="mt-1 text-sm text-gray-500">Pick a target and kick off a scan.</p>
    </div>

    <div v-if="error" class="rounded-lg bg-red-500/10 px-4 py-3 text-sm text-red-400">
      {{ error }}
    </div>

    <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-5 space-y-5">
      <!-- Mode toggle -->
      <div class="flex gap-2">
        <button
          :class="[
            'rounded-lg px-3 py-1.5 text-sm transition-colors',
            mode === 'existing'
              ? 'bg-accent/15 text-accent'
              : 'text-gray-400 hover:text-gray-200',
          ]"
          @click="mode = 'existing'"
        >
          Existing Target
        </button>
        <button
          :class="[
            'rounded-lg px-3 py-1.5 text-sm transition-colors',
            mode === 'new'
              ? 'bg-accent/15 text-accent'
              : 'text-gray-400 hover:text-gray-200',
          ]"
          @click="mode = 'new'"
        >
          New Target
        </button>
      </div>

      <!-- Existing target -->
      <div v-if="mode === 'existing'">
        <label class="mb-1.5 block text-xs text-gray-500">Target</label>
        <div class="relative">
          <select
            v-model="selectedTarget"
            :class="[
              'w-full appearance-none rounded-lg border bg-surface px-3 py-2 pr-8 text-sm text-gray-200 focus:border-accent focus:outline-none',
              fieldErrors.selectedTarget ? 'border-red-500/60' : 'border-gray-700',
            ]"
          >
            <option value="" disabled>Select a target</option>
            <option
              v-for="t in targetStore.targets"
              :key="t.id"
              :value="t.id"
            >
              {{ t.name }} ({{ t.target }})
            </option>
          </select>
          <ChevronDown class="pointer-events-none absolute right-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-500" />
        </div>
        <p v-if="fieldErrors.selectedTarget" class="mt-1 text-xs text-red-400">{{ fieldErrors.selectedTarget }}</p>
      </div>

      <!-- New target -->
      <div v-else class="space-y-4">
        <div>
          <label class="mb-1.5 block text-xs text-gray-500">Target Name</label>
          <input
            v-model="newName"
            type="text"
            placeholder="Production servers"
            :class="[
              'w-full rounded-lg border bg-surface px-3 py-2 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none',
              fieldErrors.newName ? 'border-red-500/60' : 'border-gray-700',
            ]"
          />
          <p v-if="fieldErrors.newName" class="mt-1 text-xs text-red-400">{{ fieldErrors.newName }}</p>
        </div>
        <div>
          <label class="mb-1.5 block text-xs text-gray-500">IP / CIDR / Hostname</label>
          <input
            v-model="newTarget"
            type="text"
            placeholder="192.168.1.0/24"
            :class="[
              'w-full rounded-lg border bg-surface px-3 py-2 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none',
              fieldErrors.newTarget ? 'border-red-500/60' : 'border-gray-700',
            ]"
          />
          <p v-if="fieldErrors.newTarget" class="mt-1 text-xs text-red-400">{{ fieldErrors.newTarget }}</p>
        </div>
        <div>
          <label class="mb-1.5 block text-xs text-gray-500">Port Range</label>
          <input
            v-model="newPortRange"
            type="text"
            placeholder="1-1024"
            :class="[
              'w-full rounded-lg border bg-surface px-3 py-2 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none',
              fieldErrors.newPortRange ? 'border-red-500/60' : 'border-gray-700',
            ]"
          />
          <p v-if="fieldErrors.newPortRange" class="mt-1 text-xs text-red-400">{{ fieldErrors.newPortRange }}</p>
        </div>
      </div>

      <!-- Scan name -->
      <div>
        <label class="mb-1.5 block text-xs text-gray-500">Scan Name (optional)</label>
        <input
          v-model="scanName"
          type="text"
          placeholder="Weekly audit"
          class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none"
        />
      </div>
    </div>

    <div class="flex justify-end gap-3">
      <button
        class="rounded-lg px-4 py-2 text-sm text-gray-400 hover:text-gray-200 transition-colors"
        @click="router.push('/scans')"
      >
        Cancel
      </button>
      <button
        :disabled="submitting"
        class="rounded-lg bg-accent px-5 py-2 text-sm font-medium text-white hover:bg-accent-hover transition-colors disabled:opacity-50"
        @click="submit"
      >
        {{ submitting ? 'Starting...' : 'Start Scan' }}
      </button>
    </div>
  </div>
</template>
