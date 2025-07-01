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
      class="rounded-xl border border-gray-800/60 bg-surface-raised p-5 animate-pulse"
    >
      <div class="flex items-center justify-between">
        <div class="h-4 w-24 rounded bg-gray-800" />
        <div class="h-8 w-8 rounded-lg bg-gray-800" />
      </div>
      <div class="mt-3 h-7 w-16 rounded bg-gray-800" />
    </div>
  </div>

  <div v-else-if="variant === 'chart'" class="rounded-xl border border-gray-800/60 bg-surface-raised p-5 animate-pulse">
    <div class="mb-4 h-4 w-32 rounded bg-gray-800" />
    <div class="h-64 w-full rounded-lg bg-gray-800/50" />
  </div>

  <div v-else-if="variant === 'row'" class="rounded-xl border border-gray-800/60 bg-surface-raised animate-pulse">
    <div class="px-5 py-4">
      <div class="h-4 w-40 rounded bg-gray-800" />
    </div>
    <div class="space-y-0">
      <div
        v-for="i in (count || 5)"
        :key="i"
        class="flex items-center gap-4 border-t border-gray-800/40 px-5 py-3"
      >
        <div class="h-4 w-28 rounded bg-gray-800" />
        <div class="h-4 w-36 rounded bg-gray-800/70" />
        <div class="h-4 w-16 rounded bg-gray-800/50" />
        <div class="ml-auto h-4 w-12 rounded bg-gray-800/50" />
      </div>
    </div>
  </div>

  <div v-else class="animate-pulse space-y-2">
    <div
      v-for="i in (count || 3)"
      :key="i"
      class="h-4 rounded bg-gray-800"
      :style="{ width: `${60 + Math.random() * 30}%` }"
    />
  </div>
</template>
