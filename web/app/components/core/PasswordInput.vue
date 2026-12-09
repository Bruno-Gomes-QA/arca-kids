<script setup lang="ts">
import { Eye, EyeOff } from 'lucide-vue-next'
const model = defineModel<string>()
const show = ref(false)
</script>

<template>
  <div class="relative">
    <UiInput v-model="model" :type="show ? 'text' : 'password'" class="pr-12" v-bind="$attrs" />
    <button type="button" class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground" :aria-label="show ? 'Ocultar senha' : 'Mostrar senha'" @click="show = !show">
      <component :is="show ? EyeOff : Eye" class="h-5 w-5" />
    </button>
  </div>
</template>
