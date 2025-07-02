<script setup lang="ts">
import { ShieldOff, ArrowLeft, RotateCcw } from 'lucide-vue-next'

const props = defineProps<{
  error: {
    statusCode: number
    message: string
  }
}>()

const router = useRouter()

function goHome() {
  clearError({ redirect: '/' })
}

function retry() {
  clearError()
  router.go(0)
}

const title = computed(() => {
  switch (props.error.statusCode) {
    case 404: return 'Page not found'
    case 403: return 'Access denied'
    case 500: return 'Server error'
    default: return 'Something broke'
  }
})

const description = computed(() => {
  switch (props.error.statusCode) {
    case 404: return 'The page you\'re looking for doesn\'t exist or was moved.'
    case 403: return 'You don\'t have permission to access this resource.'
    case 500: return 'The server ran into a problem. Try again in a moment.'
    default: return props.error.message || 'An unexpected error occurred.'
  }
})
</script>

<template>
  <div class="flex h-screen items-center justify-center bg-surface text-gray-100">
    <div class="max-w-md px-6 text-center">
      <ShieldOff class="mx-auto h-16 w-16 text-gray-600" />
      <p class="mt-4 text-6xl font-bold tabular-nums text-gray-700">
        {{ error.statusCode }}
      </p>
      <h1 class="mt-3 text-xl font-semibold text-gray-200">{{ title }}</h1>
      <p class="mt-2 text-sm text-gray-500">{{ description }}</p>

      <div class="mt-8 flex items-center justify-center gap-3">
        <button
          class="flex items-center gap-2 rounded-lg border border-gray-700 px-4 py-2 text-sm text-gray-300 hover:bg-surface-raised transition-colors"
          @click="goHome"
        >
          <ArrowLeft class="h-4 w-4" />
          Dashboard
        </button>
        <button
          class="flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-hover transition-colors"
          @click="retry"
        >
          <RotateCcw class="h-4 w-4" />
          Try again
        </button>
      </div>
    </div>
  </div>
</template>
