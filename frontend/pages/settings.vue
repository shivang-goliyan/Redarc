<script setup lang="ts">
const activeTab = ref<'profile' | 'alerts' | 'api_keys' | 'system'>('alerts')
const sidebarTab = ref('alerts')

const profile = reactive({
  email: '',
  currentPassword: '',
  newPassword: '',
})

const saving = ref(false)
const saved = ref(false)

const alertRules = [
  { name: 'EMAIL_ON_CRITICAL_RISK', logic: 'IF (THREAT_LVL >= 0.85) THEN EMIT(SMTP_RELAY)', enabled: true },
  { name: 'SLACK_INTEGRATION_SYNC', logic: 'PIPE(INTERNAL_BUS) -> WEBHOOK_DISPATCH(SLACK)', enabled: true },
  { name: 'TERMINAL_AUDIO_ALERTS', logic: 'SYSTEM_BEEP.PLAY(FREQ: 880HZ) ON LOG_EVENT', enabled: false },
]

async function saveProfile() {
  saving.value = true
  await new Promise((r) => setTimeout(r, 600))
  saving.value = false
  saved.value = true
  setTimeout(() => { saved.value = false }, 2000)
}

const sidebarItems = [
  { key: 'general', icon: 'settings', label: 'GENERAL' },
  { key: 'alerts', icon: 'notifications', label: 'ALERTS' },
  { key: 'security', icon: 'shield', label: 'SECURITY' },
  { key: 'network', icon: 'language', label: 'NETWORK' },
  { key: 'logging', icon: 'terminal', label: 'LOGGING' },
]
</script>

<template>
  <div class="flex flex-1 overflow-hidden">
    <!-- Sidebar -->
    <aside class="w-56 border-r border-zinc-800 bg-industrial hidden lg:flex flex-col shrink-0">
      <div class="p-4 border-b border-zinc-800">
        <h3 class="text-sm font-bold uppercase">CONFIG_NODE</h3>
        <p class="text-[10px] text-zinc-500">v4.0.2-stable</p>
      </div>
      <nav class="flex flex-col gap-1 p-4">
        <button
          v-for="item in sidebarItems"
          :key="item.key"
          :class="[
            'flex items-center gap-3 px-3 py-2 text-left transition-colors',
            sidebarTab === item.key
              ? 'bg-primary/10 border-l-2 border-primary text-primary'
              : 'text-zinc-400 hover:bg-zinc-800',
          ]"
          @click="sidebarTab = item.key"
        >
          <span class="material-symbols-outlined text-lg">{{ item.icon }}</span>
          <span class="text-xs font-bold">{{ item.label }}</span>
        </button>
      </nav>
    </aside>

    <!-- Main -->
    <div class="flex-1 overflow-y-auto bg-bg-dark">
      <div class="p-6 space-y-6 max-w-4xl">
        <div>
          <h1 class="text-3xl font-bold uppercase">SYSTEM_SETTINGS</h1>
          <p class="text-[10px] text-zinc-500 flex items-center gap-1 mt-1">
            <span class="material-symbols-outlined text-[12px]">folder</span>
            /root/config/global_parameters
          </p>
        </div>

        <!-- Tabs -->
        <div class="flex gap-1 border-b border-zinc-800">
          <button
            :class="[
              'px-4 py-3 text-xs font-bold uppercase tracking-widest transition-colors',
              activeTab === 'profile' ? 'text-primary border-b-2 border-primary' : 'text-zinc-400 hover:text-primary',
            ]"
            @click="activeTab = 'profile'"
          >
            [PROFILE]
          </button>
          <button
            :class="[
              'px-4 py-3 text-xs font-bold uppercase tracking-widest transition-colors',
              activeTab === 'alerts' ? 'text-primary border-b-2 border-primary' : 'text-zinc-400 hover:text-primary',
            ]"
            @click="activeTab = 'alerts'"
          >
            [ALERT_RULES]
          </button>
          <button
            :class="[
              'px-4 py-3 text-xs font-bold uppercase tracking-widest transition-colors',
              activeTab === 'api_keys' ? 'text-primary border-b-2 border-primary' : 'text-zinc-400 hover:text-primary',
            ]"
            @click="activeTab = 'api_keys'"
          >
            [API_KEYS]
          </button>
          <button
            :class="[
              'px-4 py-3 text-xs font-bold uppercase tracking-widest transition-colors',
              activeTab === 'system' ? 'text-primary border-b-2 border-primary' : 'text-zinc-400 hover:text-primary',
            ]"
            @click="activeTab = 'system'"
          >
            [SYSTEM_NODES]
          </button>
        </div>

        <!-- Profile tab -->
        <div v-if="activeTab === 'profile'" class="space-y-5">
          <div>
            <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest mb-2">> EMAIL</p>
            <input
              v-model="profile.email"
              type="email"
              placeholder="operator@reda.rc"
              class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-primary font-mono text-xs focus:border-primary focus:ring-0 outline-none placeholder:text-zinc-600"
            />
          </div>
          <div class="border-t border-zinc-800 pt-4 space-y-3">
            <p class="text-[10px] text-zinc-500 font-bold uppercase tracking-widest">> CHANGE_ACCESS_TOKEN</p>
            <input
              v-model="profile.currentPassword"
              type="password"
              placeholder="Current token"
              class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-primary font-mono text-xs focus:border-primary focus:ring-0 outline-none placeholder:text-zinc-600"
            />
            <input
              v-model="profile.newPassword"
              type="password"
              placeholder="New token"
              class="w-full bg-industrial border border-zinc-800 px-4 py-3 text-primary font-mono text-xs focus:border-primary focus:ring-0 outline-none placeholder:text-zinc-600"
            />
          </div>
          <button
            :disabled="saving"
            class="bg-primary hover:bg-primary/90 text-black font-bold py-3 px-6 text-xs uppercase tracking-widest disabled:opacity-50"
            @click="saveProfile"
          >
            {{ saving ? 'SAVING...' : 'APPLY_CHANGES' }}
          </button>
          <span v-if="saved" class="text-xs text-accent-mint font-bold ml-3">CONFIGURATION_SAVED</span>
        </div>

        <!-- Alert rules tab -->
        <div v-if="activeTab === 'alerts'" class="space-y-6">
          <div>
            <h3 class="text-sm font-bold uppercase">NOTIFICATION_TRIGGERS</h3>
            <p class="text-[10px] text-zinc-500 mt-1">Define logic-based triggers for system-wide broadcasts.</p>
          </div>

          <div class="space-y-4">
            <div
              v-for="rule in alertRules"
              :key="rule.name"
              class="bg-industrial border border-zinc-800 p-4 flex items-center justify-between"
            >
              <div>
                <p class="text-xs font-bold text-zinc-200">{{ rule.name }}</p>
                <p class="text-[10px] text-zinc-500 mt-1">LOGIC: {{ rule.logic }}</p>
              </div>
              <div
                :class="[
                  'w-12 h-6 flex items-center cursor-pointer transition-colors',
                  rule.enabled ? 'bg-primary justify-end' : 'bg-zinc-700 justify-start',
                ]"
                @click="rule.enabled = !rule.enabled"
              >
                <div class="w-5 h-5 bg-black mx-0.5" />
              </div>
            </div>
          </div>

          <div class="flex gap-3 pt-4">
            <button class="bg-primary hover:bg-primary/90 text-black font-bold py-3 px-6 text-xs uppercase tracking-widest">
              APPLY_CHANGES
            </button>
            <button class="border border-zinc-600 text-zinc-300 font-bold py-3 px-6 text-xs uppercase tracking-widest hover:bg-zinc-800">
              DISCARD_MODIFICATIONS
            </button>
          </div>
        </div>

        <!-- API keys tab -->
        <div v-if="activeTab === 'api_keys'" class="border border-zinc-800 bg-industrial p-8 text-center">
          <span class="material-symbols-outlined text-4xl text-zinc-700">key</span>
          <p class="mt-3 text-xs text-zinc-400 uppercase">API key management coming in future update</p>
        </div>

        <!-- System nodes tab -->
        <div v-if="activeTab === 'system'" class="border border-zinc-800 bg-industrial p-8 text-center">
          <span class="material-symbols-outlined text-4xl text-zinc-700">dns</span>
          <p class="mt-3 text-xs text-zinc-400 uppercase">System node configuration coming in future update</p>
        </div>
      </div>

      <!-- Feedback -->
      <div v-if="saved" class="fixed bottom-16 left-4 lg:left-60 p-4 border border-zinc-800 bg-industrial">
        <p class="text-[10px] text-primary font-bold uppercase">FEEDBACK_STATUS</p>
        <p class="text-xs font-bold text-accent-mint">SUCCESS: CONFIGURATION_SAVED</p>
      </div>

      <!-- Footer -->
      <div class="border-t border-zinc-800 px-6 py-2 flex justify-between items-center text-[10px] text-zinc-500 font-mono">
        <div class="flex gap-4">
          <span>UPTIME: 423:12:09</span>
          <span>OS: REDARC_OS_V1.2</span>
          <span>IP: 192.168.0.24</span>
        </div>
        <span class="flex items-center gap-1">
          <span class="w-1.5 h-1.5 bg-accent-mint rounded-full"></span> CONNECTION_SECURE
        </span>
      </div>
    </div>
  </div>
</template>
