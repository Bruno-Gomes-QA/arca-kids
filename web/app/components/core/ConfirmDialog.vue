<script setup lang="ts">
const open = defineModel<boolean>({ default: false })
defineProps<{ title: string; description: string; confirmLabel?: string; danger?: boolean; loading?: boolean }>()
const emit = defineEmits<{ confirm: [] }>()
</script>

<template>
  <UiDialog v-model="open" :title="title" :description="description">
    <template #footer>
      <UiButton variant="outline" @click="open = false">Cancelar</UiButton>
      <UiButton :variant="danger ? 'destructive' : 'default'" :loading="loading" @click="emit('confirm')">{{ confirmLabel ?? 'Confirmar' }}</UiButton>
    </template>
  </UiDialog>
</template>
