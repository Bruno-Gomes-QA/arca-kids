export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: false,
  devtools: { enabled: false },
  modules: ['@pinia/nuxt', '@nuxtjs/tailwindcss'],
  css: ['~/assets/css/main.css'],
  runtimeConfig: {
    // Runtime (NUXT_API_URL). O browser nunca fala direto com a API: passa pelo proxy Nitro (mesma origem → cookie de refresh httpOnly funciona).
    apiUrl: 'http://localhost:8000',
  },
  app: {
    head: {
      htmlAttrs: { lang: 'pt-BR' },
      title: 'Arca Kids+',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#4F9DF7' },
        { name: 'description', content: 'Check-in e check-out infantil seguro para igrejas.' },
      ],
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' },
        { rel: 'manifest', href: '/manifest.webmanifest' },
        { rel: 'apple-touch-icon', href: '/icons/icon-192.png' },
      ],
    },
  },
  tailwindcss: { cssPath: false, configPath: 'tailwind.config.ts' },
})
