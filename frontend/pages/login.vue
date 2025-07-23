<script setup lang="ts">
definePageMeta({
  layout: false,
})

const authStore = useAuthStore()
const router = useRouter()

const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)
const showPassword = ref(false)

const terminalLines = [
  { time: '0.000000', text: 'Initializing REDARC Core Protocol...', cls: 'text-primary/60' },
  { time: '0.041283', text: 'Loading kernel modules: crypto_aes_ni, auth_rsa_2048', cls: '' },
  { time: '0.128392', text: 'Network interface eth0 up: 10.0.4.15', cls: '' },
  { time: '0.459201', text: 'Handshake protocol initiated with master_node_01', cls: '' },
  { time: 'ACCESS', text: 'Authentication request received from ::ffff:192.168.1.44', cls: 'text-primary' },
  { time: '1.102834', text: 'Mapping virtual identity space...', cls: '' },
  { time: '1.459203', text: 'Fetching encrypted hash from decentralized ledger...', cls: 'text-primary/60' },
  { time: '1.992834', text: 'WARNING: Latency spike detected in node cluster 4', cls: '' },
  { time: '2.140293', text: 'System event log streaming active...', cls: '' },
  { time: '2.459203', text: 'Memory scan: OK', cls: '' },
  { time: '3.102834', text: 'Buffer allocation: 512MB RESERVED', cls: '' },
  { time: '3.459203', text: '> IDENT_SERVICE: READY', cls: 'text-primary/60' },
  { time: '4.102834', text: 'Integrity check: 0xFFFF-00A1-B2C3', cls: '' },
  { time: '4.559201', text: 'Listening on port 443...', cls: '' },
  { time: '5.120293', text: 'Waiting for user_credential_input...', cls: '' },
]

async function handleLogin() {
  error.value = ''

  if (!username.value.trim() || !password.value) {
    error.value = 'Enter username and password'
    return
  }

  loading.value = true
  try {
    await authStore.login(username.value.trim(), password.value)
    router.push('/')
  } catch (e: any) {
    if (e?.response?.status === 401 || e?.status === 401) {
      error.value = 'Invalid credentials'
    } else {
      error.value = 'Connection failed — is the backend running?'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="relative flex h-screen w-full overflow-hidden bg-bg-dark font-mono text-slate-100">
    <!-- Top Navigation -->
    <header class="absolute top-0 left-0 w-full z-50 flex items-center justify-between border-b border-white/10 bg-black/40 backdrop-blur-md px-8 py-4">
      <div class="flex items-center gap-3">
        <img src="/logo.svg" alt="REDARC" class="h-8 w-8" />
        <div class="flex flex-col">
          <h1 class="text-xl font-bold tracking-tighter text-slate-100 uppercase">
            REDARC <span class="text-primary">//</span> AUTH
          </h1>
          <span class="text-[10px] text-slate-500 font-mono tracking-widest leading-none">
            SECURE ACCESS TERMINAL V4.0.1
          </span>
        </div>
      </div>
      <div class="hidden sm:flex items-center gap-6 text-[10px] font-mono text-slate-400">
        <div class="flex flex-col items-end">
          <span>SYSTEM_STATUS: <span class="text-primary">ENCRYPTED</span></span>
          <span>UPLINK_NODE: <span class="text-primary">77.102.0.4</span></span>
        </div>
      </div>
    </header>

    <!-- Main Split Layout -->
    <main class="flex w-full h-full pt-16">
      <!-- Left: Terminal Log -->
      <section class="hidden md:flex flex-[0.6] bg-black border-r border-white/5 relative overflow-hidden flex-col p-8 font-mono text-xs text-slate-500">
        <div class="absolute inset-0 terminal-grid opacity-20 pointer-events-none"></div>
        <div class="flex-1 flex flex-col gap-1 overflow-hidden opacity-40">
          <p
            v-for="(line, i) in terminalLines"
            :key="i"
            :class="line.cls"
          >
            [ {{ line.time }} ] {{ line.text }}
          </p>
          <p>[ 5.459203] <span class="cursor-blink"></span></p>
        </div>
        <div class="mt-auto pt-4 border-t border-white/5 flex justify-between items-end">
          <div>
            <p class="text-[10px] uppercase font-bold text-slate-400 mb-1">Live Telemetry</p>
            <div class="flex gap-4">
              <div class="w-32 h-8 bg-white/5 border border-white/10 flex items-center justify-center">
                <div class="w-full h-1 bg-primary/20 mx-2 relative overflow-hidden">
                  <div class="absolute inset-0 bg-primary w-2/3"></div>
                </div>
              </div>
              <div class="w-32 h-8 bg-white/5 border border-white/10 flex items-center justify-center">
                <div class="w-full h-1 bg-primary/20 mx-2 relative overflow-hidden">
                  <div class="absolute inset-0 bg-primary w-1/4"></div>
                </div>
              </div>
            </div>
          </div>
          <div class="text-right">
            <p class="text-slate-600">DISTRIBUTION: REDARC_OS_GEN3</p>
            <p class="text-slate-600">KERNEL: 6.5.0-INDUSTRIAL-RT</p>
          </div>
        </div>
      </section>

      <!-- Right: Login Form -->
      <section class="flex-1 md:flex-[0.4] bg-[#1a1a1a] flex flex-col items-center justify-center p-8 lg:p-16">
        <div class="w-full max-w-md">
          <div class="mb-10">
            <h2 class="text-2xl font-bold tracking-tight text-slate-100 uppercase border-l-4 border-primary pl-4 mb-2">
              IDENTIFY_USER
            </h2>
            <p class="text-sm text-slate-500 uppercase tracking-widest pl-5">
              Enter secure access credentials
            </p>
          </div>

          <form class="space-y-8" @submit.prevent="handleLogin">
            <div
              v-if="error"
              class="bg-accent-crimson/10 border border-accent-crimson/30 px-4 py-3 text-xs text-accent-crimson"
            >
              {{ error }}
            </div>

            <div class="space-y-4">
              <label class="block group">
                <span class="block text-[10px] font-bold text-slate-400 uppercase mb-2 tracking-widest group-focus-within:text-primary transition-colors">
                  > USER_ID
                </span>
                <div class="relative">
                  <input
                    v-model="username"
                    type="text"
                    autocomplete="username"
                    class="w-full bg-black/40 border border-white/10 px-4 py-4 text-primary font-mono focus:ring-0 focus:border-primary placeholder:text-slate-700 outline-none transition-all"
                    placeholder="> _"
                  />
                  <div class="absolute right-4 top-1/2 -translate-y-1/2">
                    <span class="material-symbols-outlined text-slate-700 group-focus-within:text-primary/50">person</span>
                  </div>
                </div>
              </label>

              <label class="block group">
                <span class="block text-[10px] font-bold text-slate-400 uppercase mb-2 tracking-widest group-focus-within:text-primary transition-colors">
                  > ACCESS_TOKEN
                </span>
                <div class="relative">
                  <input
                    v-model="password"
                    :type="showPassword ? 'text' : 'password'"
                    autocomplete="current-password"
                    class="w-full bg-black/40 border border-white/10 px-4 py-4 text-primary font-mono focus:ring-0 focus:border-primary placeholder:text-slate-700 outline-none transition-all"
                    placeholder="> ********"
                  />
                  <button
                    type="button"
                    class="absolute right-4 top-1/2 -translate-y-1/2"
                    @click="showPassword = !showPassword"
                  >
                    <span class="material-symbols-outlined text-slate-700 group-focus-within:text-primary/50">
                      {{ showPassword ? 'visibility_off' : 'key' }}
                    </span>
                  </button>
                </div>
              </label>
            </div>

            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2">
                <input
                  id="persist"
                  type="checkbox"
                  class="w-4 h-4 bg-black/40 border-white/10 text-primary focus:ring-0"
                />
                <label
                  for="persist"
                  class="text-[10px] font-bold text-slate-500 uppercase tracking-widest cursor-pointer hover:text-slate-300"
                >
                  PERSIST_SESSION
                </label>
              </div>
              <a class="text-[10px] font-bold text-slate-500 uppercase tracking-widest hover:text-primary" href="#">
                FORGOT_TOKEN?
              </a>
            </div>

            <div class="pt-4">
              <button
                type="submit"
                :disabled="loading"
                class="w-full bg-primary hover:bg-primary/90 text-black font-bold py-5 flex items-center justify-center gap-4 transition-all disabled:opacity-50"
              >
                <template v-if="loading">
                  <span class="uppercase tracking-widest text-sm">DECRYPTING...</span>
                  <div class="flex items-center gap-1">
                    <span class="w-2 h-2 bg-black animate-pulse"></span>
                    <span class="w-2 h-2 bg-black animate-pulse" style="animation-delay: 0.2s"></span>
                    <span class="w-2 h-2 bg-black animate-pulse" style="animation-delay: 0.4s"></span>
                  </div>
                </template>
                <template v-else>
                  <span class="uppercase tracking-widest text-sm">AUTHENTICATE</span>
                  <span class="material-symbols-outlined font-bold">arrow_forward_ios</span>
                </template>
              </button>
              <div class="flex items-center justify-center gap-2 mt-6">
                <span class="text-[10px] text-slate-600 uppercase tracking-widest">NO_IDENTITY?</span>
                <NuxtLink to="/register" class="text-[10px] font-bold text-primary uppercase tracking-widest hover:underline">
                  REQUEST_ACCESS
                </NuxtLink>
              </div>
            </div>
          </form>
        </div>
      </section>
    </main>

    <!-- Status Bar -->
    <footer class="absolute bottom-0 left-0 w-full bg-black border-t border-white/10 px-8 py-2 flex items-center justify-between text-[10px] font-mono text-slate-500 z-50">
      <div class="flex gap-6">
        <span class="flex items-center gap-1">
          <span class="w-2 h-2 rounded-full bg-green-500"></span> SECURE_CONNECTION
        </span>
        <span class="hidden sm:flex items-center gap-1">
          <span class="material-symbols-outlined text-[12px]">database</span> DB_SYNC: 100%
        </span>
      </div>
      <div class="flex gap-6">
        <span class="hidden sm:inline">LOCAL_TIME: 14:32:01:044</span>
        <span class="text-primary/70 tracking-widest">REDARC SYSTEMS INC.</span>
      </div>
    </footer>
  </div>
</template>
