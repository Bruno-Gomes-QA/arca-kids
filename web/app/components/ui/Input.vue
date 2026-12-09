<script setup lang="ts">
const model = defineModel<string | number | null>()
defineProps<{ class?: string }>()
</script>

<template>
  <input v-model="model" :class="cn('flex h-11 w-full rounded-xl border-2 border-input bg-card px-4 text-sm font-semibold placeholder:font-normal placeholder:text-muted-foreground transition-colors focus-visible:outline-none focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/30 disabled:opacity-50', $props.class)">
</template>
