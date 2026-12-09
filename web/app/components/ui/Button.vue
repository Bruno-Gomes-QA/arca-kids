<script setup lang="ts">
import { cva, type VariantProps } from 'class-variance-authority'
import { Loader2 } from 'lucide-vue-next'

const variants = cva(
  'inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 ring-offset-background disabled:opacity-50 disabled:pointer-events-none active:scale-[.98]',
  {
    variants: {
      variant: {
        default: 'bg-primary text-primary-foreground shadow-sm hover:brightness-110',
        secondary: 'bg-secondary text-secondary-foreground shadow-sm hover:brightness-105',
        success: 'bg-success text-success-foreground shadow-sm hover:brightness-110',
        destructive: 'bg-destructive text-destructive-foreground shadow-sm hover:brightness-110',
        outline: 'border-2 border-input bg-card hover:bg-accent hover:text-accent-foreground',
        ghost: 'hover:bg-accent hover:text-accent-foreground',
      },
      size: { default: 'h-11 px-5 text-sm', sm: 'h-9 px-3 text-xs', lg: 'h-14 px-8 text-base', icon: 'h-10 w-10' },
    },
    defaultVariants: { variant: 'default', size: 'default' },
  },
)
type Props = VariantProps<typeof variants>
const props = withDefaults(defineProps<{ variant?: Props['variant']; size?: Props['size']; loading?: boolean; disabled?: boolean; type?: 'button' | 'submit'; class?: string }>(), { type: 'button' })
</script>

<template>
  <button :type="props.type" :class="cn(variants({ variant: props.variant, size: props.size }), props.class)" :disabled="loading || disabled">
    <Loader2 v-if="loading" class="h-4 w-4 animate-spin" />
    <slot />
  </button>
</template>
