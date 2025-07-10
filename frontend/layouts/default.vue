<script setup lang="ts">
import {
  Shield,
  LayoutDashboard,
  Radar,
  GitCompareArrows,
  Settings,
  ChevronLeft,
  ChevronRight,
  LogOut,
  Menu,
  X,
} from 'lucide-vue-next'

const collapsed = ref(false)
const mobileOpen = ref(false)
const route = useRoute()

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/scans', label: 'Scans', icon: Radar },
  { to: '/compare', label: 'Compare', icon: GitCompareArrows },
  { to: '/settings', label: 'Settings', icon: Settings },
]

const pageTitle = computed(() => {
  const name = route.name as string
  if (name === 'index') return 'Dashboard'
  if (name?.startsWith('scans')) return 'Scans'
  if (name?.startsWith('hosts')) return 'Hosts'
  if (name === 'compare') return 'Compare'
  if (name === 'settings') return 'Settings'
  return 'Redarc'
})

function isActive(path: string): boolean {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

watch(() => route.path, () => {
  mobileOpen.value = false
})
</script>

<template>
  <div class="flex h-screen overflow-hidden bg-surface text-gray-100">
    <!-- Mobile overlay -->
    <div
      v-if="mobileOpen"
      class="fixed inset-0 z-30 bg-black/60 lg:hidden"
      @click="mobileOpen = false"
    />

    <!-- Sidebar -->
    <aside
      :class="[
        collapsed ? 'w-16' : 'w-60',
        'flex flex-col border-r border-gray-800/60 bg-surface transition-all duration-200',
        'fixed inset-y-0 left-0 z-40 lg:relative',
        mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0',
      ]"
    >
      <div class="flex h-14 items-center gap-2 px-4 border-b border-gray-800/60">
        <Shield class="h-6 w-6 text-accent shrink-0" />
        <span
          v-show="!collapsed"
          class="text-lg font-semibold tracking-tight truncate"
        >
          Redarc
        </span>
        <button
          class="ml-auto lg:hidden text-gray-400 hover:text-gray-200"
          @click="mobileOpen = false"
        >
          <X class="h-5 w-5" />
        </button>
      </div>

      <nav class="flex-1 py-3 space-y-0.5 px-2">
        <NuxtLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          :class="[
            'flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors',
            isActive(item.to)
              ? 'bg-accent/10 text-accent'
              : 'text-gray-400 hover:bg-surface-raised hover:text-gray-200',
          ]"
        >
          <component :is="item.icon" class="h-5 w-5 shrink-0" />
          <span v-show="!collapsed" class="truncate">{{ item.label }}</span>
        </NuxtLink>
      </nav>

      <div class="border-t border-gray-800/60 p-2 hidden lg:block">
        <button
          class="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-gray-400 hover:bg-surface-raised hover:text-gray-200 transition-colors"
          @click="collapsed = !collapsed"
        >
          <component
            :is="collapsed ? ChevronRight : ChevronLeft"
            class="h-5 w-5 shrink-0"
          />
          <span v-show="!collapsed">Collapse</span>
        </button>
      </div>
    </aside>

    <div class="flex flex-1 flex-col overflow-hidden">
      <header class="flex h-14 items-center justify-between border-b border-gray-800/60 px-4 sm:px-6">
        <div class="flex items-center gap-3">
          <button
            class="rounded-lg p-1.5 text-gray-400 hover:bg-surface-raised hover:text-gray-200 transition-colors lg:hidden"
            @click="mobileOpen = true"
          >
            <Menu class="h-5 w-5" />
          </button>
          <h1 class="text-lg font-semibold">{{ pageTitle }}</h1>
        </div>
        <button
          class="flex items-center gap-2 text-sm text-gray-400 hover:text-gray-200 transition-colors"
        >
          <div class="flex h-7 w-7 items-center justify-center rounded-full bg-accent/20 text-xs font-medium text-accent">
            U
          </div>
          <LogOut class="h-4 w-4" />
        </button>
      </header>

      <main class="flex-1 overflow-y-auto p-4 sm:p-6">
        <slot />
      </main>
    </div>
  </div>
</template>
