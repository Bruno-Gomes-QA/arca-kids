<script setup lang="ts">
const model = defineModel<string | null>()
</script>

<template>
  <textarea v-model="model" rows="3" class="flex w-full rounded-xl border-2 border-input bg-card px-4 py-3 text-sm font-semibold placeholder:font-normal placeholder:text-muted-foreground focus-visible:outline-none focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/30" />
</template>
