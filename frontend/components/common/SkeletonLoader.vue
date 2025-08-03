<script setup lang="ts">
defineProps<{
  variant?: 'card' | 'row' | 'chart' | 'text' | 'circle'
  count?: number
}>()
</script>

<template>
  <div v-if="variant === 'card'" class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
    <div
      v-for="i in (count || 4)"
      :key="i"
      class="border border-zinc-800 bg-industrial p-5 animate-pulse"
    >
      <div class="h-3 w-24 bg-zinc-800" />
      <div class="mt-3 h-7 w-16 bg-zinc-800" />
    </div>
  </div>

  <div v-else-if="variant === 'chart'" class="border border-zinc-800 bg-industrial p-5 animate-pulse">
    <div class="mb-4 h-3 w-32 bg-zinc-800" />
    <div class="h-64 w-full bg-zinc-800/50" />
  </div>

  <div v-else-if="variant === 'row'" class="border border-zinc-800 bg-industrial animate-pulse">
    <div class="px-5 py-4">
      <div class="h-3 w-40 bg-zinc-800" />
    </div>
    <div class="space-y-0">
      <div
        v-for="i in (count || 5)"
        :key="i"
        class="flex items-center gap-4 border-t border-zinc-800 px-5 py-3"
      >
        <div class="h-3 w-28 bg-zinc-800" />
        <div class="h-3 w-36 bg-zinc-800/70" />
        <div class="h-3 w-16 bg-zinc-800/50" />
        <div class="ml-auto h-3 w-12 bg-zinc-800/50" />
      </div>
    </div>
  </div>

  <div v-else class="animate-pulse space-y-2">
    <div
      v-for="i in (count || 3)"
      :key="i"
      class="h-3 bg-zinc-800"
      :style="{ width: `${60 + Math.random() * 30}%` }"
    />
  </div>
</template>
