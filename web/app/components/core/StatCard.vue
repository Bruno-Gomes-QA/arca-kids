<script setup lang="ts">
defineProps<{ label: string; value: number | string; tone?: 'blue' | 'sun' | 'mint' | 'coral'; icon?: any }>()
const tones = { blue: 'bg-brand-blue/15 text-primary', sun: 'bg-brand-sun/25 text-secondary-foreground dark:text-brand-sun', mint: 'bg-brand-mint/20 text-success', coral: 'bg-brand-coral/15 text-destructive' }
</script>

<template>
  <UiCard class="flex items-center gap-4 p-4">
    <div :class="['grid h-12 w-12 place-items-center rounded-2xl', tones[tone ?? 'blue']]"><component :is="icon" v-if="icon" class="h-6 w-6" /></div>
    <div><div class="text-3xl font-black leading-none">{{ value }}</div><div class="mt-1 text-xs font-bold text-muted-foreground">{{ label }}</div></div>
  </UiCard>
</template>
