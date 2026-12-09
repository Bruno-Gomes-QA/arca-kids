<script setup lang="ts">
defineProps<{ title: string; hint?: string; icon?: any }>()
</script>

<template>
  <div class="flex flex-col items-center gap-2 rounded-2xl border-2 border-dashed border-border bg-card/50 px-6 py-10 text-center">
    <component :is="icon" v-if="icon" class="h-10 w-10 text-muted-foreground/60" />
    <div class="font-extrabold">{{ title }}</div>
    <div v-if="hint" class="max-w-sm text-sm text-muted-foreground">{{ hint }}</div>
    <slot />
  </div>
</template>
