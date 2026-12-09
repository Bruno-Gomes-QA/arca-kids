<script setup lang="ts">
withDefaults(defineProps<{ size?: number; text?: boolean }>(), { size: 40, text: true })
</script>

<template>
  <div class="flex items-center gap-2.5">
    <img src="/logo-mark.svg" alt="" :width="size" :height="size" class="rounded-2xl shadow-sm">
    <span v-if="text" class="text-xl font-black tracking-tight text-primary">Arca <span class="text-brand-coral">Kids</span><span class="text-brand-sun">+</span></span>
  </div>
</template>
