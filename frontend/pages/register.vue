<script setup lang="ts">
definePageMeta({
  layout: false,
})

const username = ref('')
const email = ref('')
const masterKey = ref('')
const submitting = ref(false)
const error = ref('')

function generateKey() {
  const chars = '0123456789ABCDEF'
  masterKey.value = Array.from({ length: 128 }, () => chars[Math.floor(Math.random() * 16)]).join('')
}

onMounted(generateKey)

const systemLogs = [
  { time: '10:45:01', tag: 'AUTH_INIT', cls: 'text-primary', text: 'Requesting master key generation protocol...' },
  { time: '10:44:58', tag: 'NET_SYNC', cls: 'text-primary', text: 'Handshake established with remote node 0xAF44...' },
  { time: '10:44:42', tag: 'SYS_ERR', cls: 'text-accent-crimson', text: 'Unauthorized access attempt blocked at Port 80. ID: 192.168.1.104' },
  { time: '10:44:30', tag: 'LOG_INF', cls: 'text-primary', text: 'Encryption module v2.1 loaded successfully.' },
  { time: '10:44:15', tag: 'SYS_BOOT', cls: 'text-primary', text: 'Redarc OS kernel initialization complete.' },
  { time: '10:44:02', tag: 'MEM_LOAD', cls: 'text-primary', text: 'Scanning physical memory... 64GB detected.' },
  { time: '10:43:55', tag: 'USER_LOG', cls: '', text: 'Root terminal session established.' },
  { time: '10:43:40', tag: 'DRV_MNT', cls: '', text: 'Mounting encrypted partition /dev/sda1...' },
]

async function handleRegister() {
  error.value = ''
  if (!username.value.trim() || !email.value.trim()) {
    error.value = 'All fields required'
    return
  }
  submitting.value = true
  await new Promise(r => setTimeout(r, 1200))
  submitting.value = false
}
</script>

<template>
  <div class="flex flex-col h-screen bg-bg-dark font-mono text-slate-100 overflow-hidden">
    <!-- Header -->
    <header class="flex items-center justify-between border-b border-white/10 px-8 py-4 bg-black/40 shrink-0">
      <div class="flex items-center gap-3">
        <img src="/logo.svg" alt="REDARC" class="h-7 w-7" />
        <div class="flex flex-col">
          <h1 class="text-xl font-bold tracking-tighter uppercase">REDARC SYSTEM CORE</h1>
          <span class="text-[10px] text-zinc-500 tracking-widest">SECURE_CHANNEL_V4.4.0-STABLE</span>
        </div>
      </div>
      <div class="hidden sm:flex items-center gap-4 text-[10px] text-zinc-400">
        <span class="flex items-center gap-1">
          <span class="w-1.5 h-1.5 bg-primary rounded-full"></span> NETWORK: ACTIVE
        </span>
        <span>ENC: AES-256-GCM</span>
      </div>
    </header>

    <main class="flex-1 flex overflow-hidden">
      <!-- Left: Event log -->
      <section class="hidden md:flex flex-[0.55] bg-black border-r border-white/5 flex-col p-6 overflow-hidden">
        <div class="flex items-center justify-between mb-4">
          <div class="flex items-center gap-2">
            <span class="w-2 h-2 bg-primary"></span>
            <span class="text-xs font-bold text-primary uppercase">SYSTEM_EVENT_LOG</span>
          </div>
          <span class="text-[10px] text-zinc-600">REFRESH_RATE: 500MS</span>
        </div>

        <div class="flex-1 space-y-2 overflow-y-auto">
          <div
            v-for="(log, i) in systemLogs"
            :key="i"
            :class="['flex gap-4 py-2 text-xs', i === 0 ? 'border-l-2 border-primary bg-primary/5 pl-3' : 'border-l-2 border-transparent pl-3']"
          >
            <span class="text-zinc-500 shrink-0">[{{ log.time }}]</span>
            <span :class="[log.cls || 'text-primary', 'shrink-0 font-bold']">{{ log.tag }}</span>
            <span class="text-zinc-400">{{ log.text }}</span>
          </div>
        </div>

        <div class="mt-4 pt-4 border-t border-white/5">
          <div class="bg-zinc-900/50 border border-zinc-800 p-3 flex items-center gap-2 text-xs text-zinc-500">
            <span class="text-primary">></span> system_status --verbose --monitor_<span class="cursor-blink"></span>
          </div>
        </div>
      </section>

      <!-- Right: Registration form -->
      <section class="flex-1 md:flex-[0.45] flex flex-col p-8 lg:p-12 overflow-y-auto">
        <div class="max-w-lg">
          <h2 class="text-3xl font-bold uppercase mb-1">REGISTRATION</h2>
          <p class="text-xs text-primary uppercase tracking-widest mb-8">SECURED SYSTEM ACCESS PORTAL</p>

          <div v-if="error" class="border border-accent-crimson/30 bg-accent-crimson/5 px-4 py-3 text-xs text-accent-crimson mb-6">
            {{ error }}
          </div>

          <form class="space-y-6" @submit.prevent="handleRegister">
            <div>
              <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">USERNAME</p>
              <input
                v-model="username"
                type="text"
                placeholder="> IDENTITY"
                class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-primary font-mono text-xs focus:border-primary focus:ring-0 outline-none placeholder:text-zinc-600"
              />
            </div>

            <div>
              <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">ACCESS EMAIL</p>
              <input
                v-model="email"
                type="email"
                placeholder="> NODE@REDA.RC"
                class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-primary font-mono text-xs focus:border-primary focus:ring-0 outline-none placeholder:text-zinc-600"
              />
            </div>

            <div>
              <div class="flex items-center justify-between mb-2">
                <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest">MASTER KEY GENERATION</p>
                <button type="button" class="text-primary" @click="generateKey">
                  <span class="material-symbols-outlined text-sm">refresh</span>
                </button>
              </div>
              <div class="relative">
                <div class="w-full bg-primary/10 border border-primary/30 p-4 font-mono text-[10px] text-primary break-all leading-relaxed">
                  {{ masterKey }}
                </div>
                <span class="absolute top-2 right-2 text-[10px] text-zinc-500 bg-industrial px-1">SECURE_OUTPUT</span>
              </div>
              <p class="mt-2 text-[10px] text-zinc-500 italic text-right">
                CRITICAL: Save this hex string in a secure physical location.
              </p>
            </div>

            <button
              type="submit"
              :disabled="submitting"
              class="w-full bg-primary hover:bg-primary/90 text-black font-bold py-4 flex items-center justify-center gap-3 text-xs uppercase tracking-widest disabled:opacity-50"
            >
              {{ submitting ? 'PROCESSING...' : 'INITIALIZE REGISTRATION' }}
              <span class="material-symbols-outlined text-sm">arrow_forward</span>
            </button>

            <div class="flex items-center justify-between">
              <div class="flex gap-2">
                <span class="w-2 h-2 bg-primary"></span>
                <span class="w-2 h-2 bg-zinc-600"></span>
                <span class="w-2 h-2 bg-zinc-600"></span>
              </div>
              <NuxtLink to="/login" class="text-[10px] text-zinc-500 hover:text-primary uppercase tracking-widest">
                ABORT_PROCESS
              </NuxtLink>
            </div>
          </form>
        </div>

        <div class="mt-auto pt-8 flex justify-between text-[10px] text-zinc-600">
          <div>
            <span class="font-bold">PROTOCOL</span>
            <p>RD-SRV-909</p>
          </div>
          <div class="text-right">
            <span class="font-bold">UPTIME</span>
            <p>99.9997%</p>
          </div>
        </div>
      </section>
    </main>
  </div>
</template>
