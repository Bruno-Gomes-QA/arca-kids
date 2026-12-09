<script setup lang="ts">
const model = defineModel<string | number | null>()
defineProps<{ class?: string }>()
</script>

<template>
  <select v-model="model" :class="cn('flex h-11 w-full rounded-xl border-2 border-input bg-card px-3 text-sm font-semibold focus-visible:outline-none focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/30 disabled:opacity-50', $props.class)">
    <slot />
  </select>
</template>
