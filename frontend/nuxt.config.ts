export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: false },
  css: [
    '~/assets/styles/tokens.css',
    '~/assets/styles/ftui.css',
    '~/assets/styles/base.css',
    '~/assets/styles/admin.css',
  ],
  routeRules: {
    '/admin': { ssr: false },
  },
  app: {
    head: {
      htmlAttrs: { lang: 'ru' },
      title: 'Fatykhov Tech',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#090a0b' },
      ],
    },
  },
  runtimeConfig: {
    apiBase: 'http://localhost:8000',
    public: {
      apiBase: 'http://localhost:8000',
    },
  },
  typescript: {
    strict: true,
  },
})
