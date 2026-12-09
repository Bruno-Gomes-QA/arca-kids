<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useHead({ title: 'Termo de consentimento — Arca Kids+' })
const { data } = await useAsyncData('terms', () => $fetch<{ version: string; text: string }>('/api/auth/terms'))
</script>

<template>
  <UiCard class="p-6 sm:p-8">
    <h1 class="mb-1 text-xl font-black">Termo de consentimento</h1>
    <p class="mb-4 text-xs text-muted-foreground">Versão {{ data?.version }}</p>
    <pre class="whitespace-pre-wrap font-sans text-sm leading-relaxed">{{ data?.text }}</pre>
    <NuxtLink to="/login" class="mt-6 inline-block text-sm font-extrabold text-primary hover:underline">← Voltar</NuxtLink>
  </UiCard>
</template>
