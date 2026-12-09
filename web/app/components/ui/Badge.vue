<script setup lang="ts">
import { cva } from 'class-variance-authority'
const v = cva('inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-extrabold', {
  variants: {
    tone: {
      neutral: 'bg-muted text-muted-foreground',
      info: 'bg-accent text-accent-foreground',
      success: 'bg-success/15 text-success',
      warning: 'bg-warning/20 text-warning-foreground dark:text-warning',
      danger: 'bg-destructive/15 text-destructive',
    },
  },
  defaultVariants: { tone: 'neutral' },
})
defineProps<{ tone?: 'neutral' | 'info' | 'success' | 'warning' | 'danger' }>()
</script>
<template><span :class="v({ tone })"><slot /></span></template>
