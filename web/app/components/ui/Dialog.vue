<script setup lang="ts">
import { X } from 'lucide-vue-next'
const open = defineModel<boolean>({ default: false })
defineProps<{ title: string; description?: string }>()
function onKey(e: KeyboardEvent) { if (e.key === 'Escape') open.value = false }
watch(open, (v) => { if (import.meta.client) { v ? window.addEventListener('keydown', onKey) : window.removeEventListener('keydown', onKey) } })
onBeforeUnmount(() => { if (import.meta.client) window.removeEventListener('keydown', onKey) })
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="fixed inset-0 z-50 flex items-end justify-center sm:items-center">
      <div class="absolute inset-0 bg-foreground/40 backdrop-blur-sm" @click="open = false" />
      <div role="dialog" aria-modal="true" class="relative max-h-[92vh] w-full overflow-y-auto rounded-t-3xl border-2 border-border bg-card p-6 shadow-2xl animate-slide-up sm:max-w-lg sm:rounded-3xl sm:animate-pop-in">
        <button class="absolute right-4 top-4 rounded-full p-1.5 text-muted-foreground hover:bg-muted" aria-label="Fechar" @click="open = false"><X class="h-5 w-5" /></button>
        <h2 class="pr-8 text-lg font-extrabold">{{ title }}</h2>
        <p v-if="description" class="mt-1 text-sm text-muted-foreground">{{ description }}</p>
        <div class="mt-5"><slot /></div>
        <div v-if="$slots.footer" class="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end"><slot name="footer" /></div>
      </div>
    </div>
  </Teleport>
</template>
