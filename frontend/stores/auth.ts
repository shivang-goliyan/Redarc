import { defineStore } from 'pinia'

interface AuthTokens {
  access: string
  refresh: string
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    authenticated: false,
    username: null as string | null,
  }),

  actions: {
    init() {
      if (import.meta.client) {
        this.authenticated = !!localStorage.getItem('access_token')
      }
    },

    async login(username: string, password: string): Promise<void> {
      const config = useRuntimeConfig()
      const baseURL = config.public.apiBase as string

      const tokens = await $fetch<AuthTokens>('/auth/token/', {
        baseURL,
        method: 'POST',
        body: { username, password },
      })

      localStorage.setItem('access_token', tokens.access)
      localStorage.setItem('refresh_token', tokens.refresh)
      this.authenticated = true
      this.username = username
    },

    logout() {
      if (import.meta.client) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
      }
      this.authenticated = false
      this.username = null
      navigateTo('/login')
    },

    checkAuth(): boolean {
      if (import.meta.client) {
        this.authenticated = !!localStorage.getItem('access_token')
      }
      return this.authenticated
    },
  },
})
