<script setup lang="ts">
const route = useRoute()
const authStore = useAuthStore()
const mobileOpen = ref(false)

const navItems = [
  { to: '/', label: 'DASHBOARD' },
  { to: '/scans', label: 'SCANS' },
  { to: '/compare', label: 'COMPARE' },
  { to: '/settings', label: 'SETTINGS' },
]

function isActive(path: string): boolean {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

watch(() => route.path, () => {
  mobileOpen.value = false
})
</script>

<template>
  <div class="flex flex-col h-screen overflow-hidden bg-bg-dark text-slate-100 font-mono">
    <!-- Header -->
    <header class="flex items-center justify-between whitespace-nowrap border-b border-zinc-800 px-6 py-3 bg-industrial shrink-0">
      <div class="flex items-center gap-8">
        <NuxtLink to="/" class="flex items-center gap-3 text-primary">
          <img src="/logo.svg" alt="REDARC" class="h-7 w-7" />
          <h2 class="text-xl font-bold leading-tight tracking-tighter hidden sm:block">REDARC</h2>
        </NuxtLink>
        <nav class="hidden md:flex items-center gap-6">
          <NuxtLink
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            :class="[
              'text-xs font-bold transition-colors',
              isActive(item.to)
                ? 'text-primary border-b-2 border-primary pb-1'
                : 'text-slate-400 hover:text-primary',
            ]"
          >
            [{{ item.label }}]
          </NuxtLink>
        </nav>
      </div>
      <div class="flex items-center gap-3">
        <div class="hidden lg:flex items-center bg-zinc-900 border border-zinc-700 px-3 py-1">
          <span class="material-symbols-outlined text-zinc-500 text-sm">search</span>
          <input
            class="bg-transparent border-none focus:ring-0 text-xs text-slate-100 placeholder:text-zinc-600 w-48 outline-none"
            placeholder="CMD_SEARCH..."
            type="text"
          />
        </div>
        <div class="flex gap-1">
          <button class="flex items-center justify-center border border-zinc-700 bg-zinc-900 hover:bg-zinc-800 p-2">
            <span class="material-symbols-outlined text-primary text-sm">notifications</span>
          </button>
          <NuxtLink
            to="/settings"
            class="flex items-center justify-center border border-zinc-700 bg-zinc-900 hover:bg-zinc-800 p-2"
          >
            <span class="material-symbols-outlined text-primary text-sm">settings</span>
          </NuxtLink>
          <button
            class="hidden md:flex items-center justify-center border border-zinc-700 bg-zinc-900 hover:bg-zinc-800 p-2"
            title="DISCONNECT"
            @click="authStore.logout()"
          >
            <span class="material-symbols-outlined text-accent-crimson text-sm">logout</span>
          </button>
        </div>
        <!-- Mobile menu -->
        <button
          class="md:hidden flex items-center justify-center border border-zinc-700 bg-zinc-900 hover:bg-zinc-800 p-2"
          @click="mobileOpen = !mobileOpen"
        >
          <span class="material-symbols-outlined text-primary text-sm">menu</span>
        </button>
      </div>
    </header>

    <!-- Mobile nav dropdown -->
    <div
      v-if="mobileOpen"
      class="md:hidden bg-industrial border-b border-zinc-800 px-6 py-3 flex flex-col gap-2 z-50"
    >
      <NuxtLink
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        :class="[
          'text-xs font-bold py-2 px-3 transition-colors',
          isActive(item.to)
            ? 'text-primary bg-primary/10 border-l-2 border-primary'
            : 'text-slate-400 hover:text-primary',
        ]"
      >
        {{ item.label }}
      </NuxtLink>
      <button
        class="text-xs font-bold text-accent-crimson py-2 px-3 text-left hover:bg-zinc-800"
        @click="authStore.logout()"
      >
        DISCONNECT
      </button>
    </div>

    <!-- Content area -->
    <main class="flex-1 overflow-y-auto">
      <slot />
    </main>

    <!-- Footer status bar -->
    <footer class="bg-industrial border-t border-zinc-800 px-6 py-2 flex justify-between items-center shrink-0">
      <div class="flex gap-6 items-center">
        <div class="flex items-center gap-2">
          <div class="w-1.5 h-1.5 rounded-full bg-accent-mint shadow-[0_0_5px_#00FF99]"></div>
          <span class="text-[10px] font-bold text-zinc-400">DATABASE_ONLINE</span>
        </div>
        <div class="hidden sm:flex items-center gap-2">
          <div class="w-1.5 h-1.5 rounded-full bg-accent-mint shadow-[0_0_5px_#00FF99]"></div>
          <span class="text-[10px] font-bold text-zinc-400">API_GATEWAY_UP</span>
        </div>
        <div class="hidden md:flex items-center gap-2">
          <span class="text-[10px] font-bold text-zinc-500 uppercase">Latency:</span>
          <span class="text-[10px] font-bold text-primary">12ms</span>
        </div>
      </div>
      <div class="text-[10px] text-zinc-600 font-bold hidden sm:block">
        REDARC_PROPRIETARY // UNCLASSIFIED // 2024.Q2
      </div>
    </footer>
  </div>
</template>
