<script setup lang="ts">
const props = defineProps<{
  error: {
    statusCode: number
    message: string
  }
}>()

function goHome() {
  clearError({ redirect: '/' })
}

function retry() {
  window.location.reload()
}

const hexDump = computed(() => {
  const str = `FREEZE_SYSTEM_${props.error.statusCode}_${props.error.message?.slice(0, 20) || 'UNKNOWN'}`
  return str.split('').map(c => '0x' + c.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0')).join(' ')
})
</script>

<template>
  <div class="flex flex-col h-screen bg-bg-dark font-mono text-slate-100">
    <!-- Header -->
    <header class="flex items-center justify-between border-b border-white/10 px-8 py-4 bg-black/40">
      <div class="flex items-center gap-3">
        <img src="/logo.svg" alt="REDARC" class="h-7 w-7" />
        <h1 class="text-xl font-bold tracking-tighter uppercase">
          SYSTEM_OS <span class="text-primary">//</span> ARCH_V.11
        </h1>
      </div>
      <div class="flex gap-2">
        <button class="border border-zinc-700 bg-zinc-900 p-2 hover:bg-zinc-800">
          <span class="material-symbols-outlined text-primary text-sm">security</span>
        </button>
        <button class="border border-zinc-700 bg-zinc-900 p-2 hover:bg-zinc-800">
          <span class="material-symbols-outlined text-primary text-sm">grid_view</span>
        </button>
      </div>
    </header>

    <!-- Main -->
    <main class="flex-1 flex flex-col items-center justify-center p-8 relative overflow-hidden">
      <!-- Background metadata -->
      <div class="absolute top-8 right-8 text-right text-[10px] text-zinc-600 hidden sm:block">
        <p>UID: {{ Math.random().toString(36).slice(2, 14).toUpperCase() }}</p>
        <p>ZONE: SECTOR_01</p>
        <p>KERNEL: 6.2.0-STABLE-PANIC</p>
      </div>

      <!-- Error display -->
      <div class="text-center">
        <div class="border-t-2 border-b-2 border-primary py-4 mb-6">
          <h1 class="text-7xl sm:text-8xl font-bold text-primary text-glow tabular-nums">
            ERROR_CODE: {{ error.statusCode }}
          </h1>
        </div>

        <div class="inline-block bg-primary px-4 py-1 mb-4">
          <span class="text-black text-xs font-bold uppercase tracking-widest">STATUS: CRITICAL_FAILURE</span>
        </div>

        <p class="text-xl font-bold uppercase tracking-wider text-zinc-300 mb-8">
          THE_REQUESTED_RESOURCE_IS_OFFLINE_OR_ACCESS_DENIED.
        </p>

        <!-- Hex dump -->
        <div class="bg-zinc-900/50 border border-zinc-800 p-4 max-w-lg mx-auto mb-8 text-left">
          <p class="text-[10px] text-zinc-500 mb-2">MEMORY_DUMP / SYSTEM_TRACE</p>
          <p class="text-[10px] text-zinc-400 font-mono break-all leading-relaxed">
            {{ hexDump }}
          </p>
        </div>

        <!-- CTA -->
        <button
          class="bg-primary hover:bg-primary/90 text-black font-bold py-4 px-8 text-xs uppercase tracking-widest flex items-center gap-3 mx-auto"
          @click="goHome"
        >
          <span class="material-symbols-outlined text-sm">home</span>
          [ RETURN_TO_COMMAND_CENTER ]
        </button>
      </div>

      <!-- Bottom left metadata -->
      <div class="absolute bottom-8 left-8 text-[10px] text-accent-crimson/60 space-y-0.5">
        <p>LATENCY: NULL</p>
        <p>UPLINK: DISCONNECTED</p>
        <p>ENCRYPTION: AES_256_OFFLINE</p>
      </div>
    </main>

    <!-- Footer -->
    <footer class="border-t border-white/10 px-8 py-2 flex justify-between items-center text-[10px] font-mono text-zinc-500">
      <div class="flex gap-6">
        <span>NODE: ERROR_HANDLER</span>
        <span>PROC: RESTRICTED</span>
      </div>
      <div class="flex gap-6">
        <span>REF: INTERNAL_LOG_{{ error.statusCode }}</span>
        <span>TIMESTAMP: {{ Date.now() }}</span>
      </div>
    </footer>
  </div>
</template>
