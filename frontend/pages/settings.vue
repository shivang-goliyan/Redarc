<script setup lang="ts">
import { Bell, User, Key, AlertTriangle } from 'lucide-vue-next'

const activeTab = ref<'profile' | 'alerts'>('profile')

const profile = reactive({
  email: '',
  currentPassword: '',
  newPassword: '',
})

const saving = ref(false)
const saved = ref(false)

async function saveProfile() {
  saving.value = true
  // placeholder — not wired to backend yet
  await new Promise((r) => setTimeout(r, 600))
  saving.value = false
  saved.value = true
  setTimeout(() => { saved.value = false }, 2000)
}
</script>

<template>
  <div class="mx-auto max-w-2xl space-y-6">
    <h2 class="text-lg font-semibold text-gray-100">Settings</h2>

    <div class="flex gap-2 border-b border-gray-800/60 pb-0">
      <button
        :class="[
          'px-4 py-2.5 text-sm transition-colors',
          activeTab === 'profile'
            ? 'border-b-2 border-accent text-accent'
            : 'text-gray-400 hover:text-gray-200',
        ]"
        @click="activeTab = 'profile'"
      >
        <span class="flex items-center gap-2">
          <User class="h-4 w-4" />
          Profile
        </span>
      </button>
      <button
        :class="[
          'px-4 py-2.5 text-sm transition-colors',
          activeTab === 'alerts'
            ? 'border-b-2 border-accent text-accent'
            : 'text-gray-400 hover:text-gray-200',
        ]"
        @click="activeTab = 'alerts'"
      >
        <span class="flex items-center gap-2">
          <Bell class="h-4 w-4" />
          Alert Rules
        </span>
      </button>
    </div>

    <!-- Profile tab -->
    <div v-if="activeTab === 'profile'" class="rounded-xl border border-gray-800/60 bg-surface-raised p-5 space-y-5">
      <div>
        <label class="mb-1.5 block text-xs text-gray-500">Email</label>
        <input
          v-model="profile.email"
          type="email"
          placeholder="you@example.com"
          class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none"
        />
      </div>

      <div class="border-t border-gray-800/40 pt-4">
        <h3 class="mb-3 flex items-center gap-2 text-sm text-gray-400">
          <Key class="h-3.5 w-3.5" />
          Change Password
        </h3>
        <div class="space-y-3">
          <input
            v-model="profile.currentPassword"
            type="password"
            placeholder="Current password"
            class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none"
          />
          <input
            v-model="profile.newPassword"
            type="password"
            placeholder="New password"
            class="w-full rounded-lg border border-gray-700 bg-surface px-3 py-2 text-sm text-gray-200 placeholder:text-gray-600 focus:border-accent focus:outline-none"
          />
        </div>
      </div>

      <div class="flex items-center gap-3 pt-2">
        <button
          :disabled="saving"
          class="rounded-lg bg-accent px-5 py-2 text-sm font-medium text-white hover:bg-accent-hover transition-colors disabled:opacity-50"
          @click="saveProfile"
        >
          {{ saving ? 'Saving...' : 'Save Changes' }}
        </button>
        <span v-if="saved" class="text-sm text-emerald-400">Saved</span>
      </div>
    </div>

    <!-- Alerts tab -->
    <div v-if="activeTab === 'alerts'" class="space-y-4">
      <div class="rounded-xl border border-gray-800/60 bg-surface-raised p-8 text-center">
        <AlertTriangle class="mx-auto h-10 w-10 text-gray-600" />
        <p class="mt-3 text-sm text-gray-400">Alert rules are coming in a future update.</p>
        <p class="mt-1 text-xs text-gray-600">
          You'll be able to set thresholds for risk score changes, new CVEs, and scan failures.
        </p>
      </div>
    </div>
  </div>
</template>
