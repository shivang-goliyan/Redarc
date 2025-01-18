export default defineNuxtConfig({
  ssr: false,

  modules: [
    '@pinia/nuxt',
    '@nuxtjs/tailwindcss',
  ],

  runtimeConfig: {
    public: {
      apiBase: 'http://localhost:8001/api/v1',
    },
  },

  tailwindcss: {
    config: {
      darkMode: 'class',
    },
  },

  compatibilityDate: '2025-01-01',
})
