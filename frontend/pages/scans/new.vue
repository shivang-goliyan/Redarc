<script setup lang="ts">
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
const osFingerprinting = ref(true)
const serviceDetection = ref(false)

const fieldErrors = reactive<Record<string, string>>({})

onMounted(() => {
  targetStore.fetchTargets()
})

function validateFields(): boolean {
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
        fieldErrors.newTarget = 'ERROR: INVALID_CIDR_BLOCK'
      }
    }
    if (newPortRange.value.trim() && !/^\d+(-\d+)?(,\d+(-\d+)?)*$/.test(newPortRange.value.trim())) {
      fieldErrors.newPortRange = 'Invalid port range'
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
  <div class="flex-1 overflow-y-auto bg-bg-dark">
    <!-- Breadcrumb -->
    <div class="border-b border-zinc-800 px-6 py-3 text-[10px] text-zinc-500 font-bold uppercase tracking-widest">
      <NuxtLink to="/" class="hover:text-primary">SYSTEM</NuxtLink>
      <span class="mx-2">/</span>
      <NuxtLink to="/scans" class="hover:text-primary">SCANS</NuxtLink>
      <span class="mx-2">/</span>
      <span class="text-primary">NEW_SCAN_WIZARD</span>
    </div>

    <div class="p-6">
      <div class="flex gap-8">
        <!-- System status sidebar -->
        <div class="hidden lg:block w-56 shrink-0">
          <div class="border border-zinc-800 bg-industrial p-4 space-y-6">
            <h3 class="text-xs font-bold text-primary uppercase tracking-widest">SYSTEM_STATUS</h3>
            <div class="space-y-4">
              <div class="flex items-center gap-3">
                <span class="material-symbols-outlined text-primary text-lg">memory</span>
                <div>
                  <p class="text-[10px] text-zinc-500">CORE_LOAD</p>
                  <p class="text-sm font-bold">12.4%</p>
                </div>
              </div>
              <div class="flex items-center gap-3">
                <span class="material-symbols-outlined text-primary text-lg">sync</span>
                <div>
                  <p class="text-[10px] text-zinc-500">PROXY_NODE</p>
                  <p class="text-sm font-bold">ACTIVE</p>
                </div>
              </div>
              <div class="flex items-center gap-3">
                <span class="material-symbols-outlined text-primary text-lg">shield</span>
                <div>
                  <p class="text-[10px] text-zinc-500">ANONYMITY</p>
                  <p class="text-sm font-bold">98.2%</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Main form -->
        <div class="flex-1 max-w-2xl space-y-8">
          <div>
            <div class="border-l-4 border-primary pl-4">
              <h2 class="text-3xl font-bold text-slate-100 uppercase tracking-tight">NEW_SCAN_WIZARD</h2>
              <p class="text-xs text-zinc-500 uppercase tracking-widest mt-1">
                INITIALIZING_TACTICAL_OVERLAY_V4.0.2
              </p>
            </div>
          </div>

          <div v-if="error" class="border border-accent-crimson/30 bg-accent-crimson/5 px-4 py-3 text-xs text-accent-crimson">
            {{ error }}
          </div>

          <!-- Mode toggle -->
          <div>
            <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-3">SELECT_OPERATION_MODE</p>
            <div class="grid grid-cols-2 border border-zinc-800">
              <button
                :class="[
                  'py-4 text-xs font-bold uppercase tracking-widest transition-colors',
                  mode === 'existing' ? 'bg-primary text-black' : 'bg-industrial text-zinc-400 hover:text-primary',
                ]"
                @click="mode = 'existing'"
              >
                [ EXISTING_TARGET ]
              </button>
              <button
                :class="[
                  'py-4 text-xs font-bold uppercase tracking-widest transition-colors',
                  mode === 'new' ? 'bg-primary text-black' : 'bg-industrial text-zinc-400 hover:text-primary',
                ]"
                @click="mode = 'new'"
              >
                [ NEW_TARGET ]
              </button>
            </div>
          </div>

          <!-- Existing target -->
          <div v-if="mode === 'existing'" class="space-y-4">
            <div>
              <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">TARGET_ADDRESS</p>
              <select
                v-model="selectedTarget"
                :class="[
                  'w-full bg-industrial border px-4 py-4 text-primary font-mono focus:ring-0 focus:border-primary outline-none',
                  fieldErrors.selectedTarget ? 'border-accent-crimson/60' : 'border-zinc-800',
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
              <p v-if="fieldErrors.selectedTarget" class="mt-1 text-[10px] text-accent-crimson">{{ fieldErrors.selectedTarget }}</p>
            </div>
          </div>

          <!-- New target -->
          <div v-else class="space-y-4">
            <div>
              <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">TARGET_ADDRESS</p>
              <input
                v-model="newTarget"
                type="text"
                placeholder="192.168.1.0/24"
                :class="[
                  'w-full bg-industrial border px-4 py-4 text-primary font-mono focus:ring-0 focus:border-primary placeholder:text-zinc-600 outline-none',
                  fieldErrors.newTarget ? 'border-accent-crimson/60' : 'border-zinc-800',
                ]"
              />
              <p v-if="fieldErrors.newTarget" class="mt-1 text-[10px] text-accent-crimson flex items-center gap-1">
                <span class="material-symbols-outlined text-[12px]">error</span>
                {{ fieldErrors.newTarget }}
              </p>
            </div>

            <div class="grid grid-cols-2 gap-4">
              <div>
                <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">PORT_RANGE</p>
                <input
                  v-model="newPortRange"
                  type="text"
                  placeholder="1-1024"
                  :class="[
                    'w-full bg-industrial border px-4 py-4 text-primary font-mono focus:ring-0 focus:border-primary placeholder:text-zinc-600 outline-none',
                    fieldErrors.newPortRange ? 'border-accent-crimson/60' : 'border-zinc-800',
                  ]"
                />
                <p class="mt-1 text-[10px] text-zinc-600">DEFAULT: 1-1024 (WELL_KNOWN)</p>
              </div>
              <div>
                <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">INTENSITY_LEVEL</p>
                <div class="w-full bg-industrial border border-zinc-800 px-4 py-4 text-primary font-mono">
                  02_NORMAL
                </div>
              </div>
            </div>

            <div>
              <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">TARGET_NAME</p>
              <input
                v-model="newName"
                type="text"
                placeholder="Production servers"
                :class="[
                  'w-full bg-industrial border px-4 py-4 text-primary font-mono focus:ring-0 focus:border-primary placeholder:text-zinc-600 outline-none',
                  fieldErrors.newName ? 'border-accent-crimson/60' : 'border-zinc-800',
                ]"
              />
              <p v-if="fieldErrors.newName" class="mt-1 text-[10px] text-accent-crimson">{{ fieldErrors.newName }}</p>
            </div>
          </div>

          <div class="border-t border-zinc-800 pt-4 space-y-3">
            <div class="flex items-center gap-3">
              <input
                v-model="osFingerprinting"
                type="checkbox"
                class="w-4 h-4 bg-industrial border-zinc-700 text-primary focus:ring-0"
              />
              <span class="text-xs font-bold text-zinc-300 uppercase">OS_FINGERPRINTING</span>
            </div>
            <div class="flex items-center gap-3">
              <input
                v-model="serviceDetection"
                type="checkbox"
                class="w-4 h-4 bg-industrial border-zinc-700 text-primary focus:ring-0"
              />
              <span class="text-xs font-bold text-zinc-300 uppercase">SERVICE_VERSION_DETECTION</span>
            </div>
          </div>

          <div class="border-t border-zinc-800 pt-6 flex items-center justify-between">
            <p class="text-[10px] text-zinc-500 max-w-xs">
              BY INITIALIZING THIS OPERATION YOU ADHERE TO THE REDARC PROTOCOLS AND AUTHORIZATION AGREEMENTS.
            </p>
            <button
              :disabled="submitting"
              class="bg-primary hover:bg-primary/90 text-black font-bold py-4 px-8 text-xs uppercase tracking-widest transition-colors disabled:opacity-50 flex items-center gap-2"
              @click="submit"
            >
              {{ submitting ? 'INITIALIZING...' : 'INITIALIZE_SCAN' }}
              <span class="material-symbols-outlined text-sm">bolt</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Footer -->
    <div class="border-t border-zinc-800 px-6 py-2 flex justify-between items-center text-[10px] text-zinc-500 font-mono">
      <div class="flex gap-4">
        <span class="flex items-center gap-1">
          <span class="w-1.5 h-1.5 bg-accent-mint rounded-full"></span> ONLINE
        </span>
        <span>SECURE_LAYER: TLS_1.3</span>
        <span>LATENCY: 14MS</span>
      </div>
      <span>REDARC_OS // SESSION: 8X-992-ALPHA</span>
    </div>
  </div>
</template>
