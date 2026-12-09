<template>
  <div class="relative flex min-h-screen flex-col items-center justify-center bg-confetti px-4 py-10">
    <div v-if="$route.path !== '/login'" class="mb-6 animate-slide-up"><CoreLogo :size="52" /></div>
    <div class="w-full max-w-md animate-pop-in"><slot /></div>
    <p class="mt-8 text-center text-xs text-muted-foreground">Dados de crianças protegidos conforme a LGPD · <NuxtLink to="/termos" class="font-bold underline">Termo de consentimento</NuxtLink></p>
  </div>
</template>
