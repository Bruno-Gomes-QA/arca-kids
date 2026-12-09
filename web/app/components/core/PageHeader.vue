<script setup lang="ts">
defineProps<{ title: string; subtitle?: string; icon?: any }>()
</script>

<template>
  <div class="mb-6 flex flex-wrap items-center justify-between gap-3">
    <div class="flex items-center gap-3">
      <div v-if="icon" class="grid h-11 w-11 place-items-center rounded-2xl bg-accent text-accent-foreground"><component :is="icon" class="h-6 w-6" /></div>
      <div>
        <h1 class="text-2xl font-extrabold leading-tight">{{ title }}</h1>
        <p v-if="subtitle" class="text-sm text-muted-foreground">{{ subtitle }}</p>
      </div>
    </div>
    <div class="flex items-center gap-2"><slot /></div>
  </div>
</template>
