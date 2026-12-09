<script setup lang="ts">
import { toast } from 'vue-sonner'

definePageMeta({ layout: 'auth' })
const email = ref('')
const sent = ref(false)
const loading = ref(false)

async function submit() {
  loading.value = true
  try {
    await $fetch('/api/auth/forgot-password', { method: 'POST', body: { email: email.value.trim() } })
    sent.value = true
  } catch (e) {
    sent.value = false
    toast.error(apiError(e))
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <UiCard class="p-6 sm:p-8">
    <h1 class="text-2xl font-black">Esqueceu a senha?</h1>
    <div v-if="sent" class="mt-4 rounded-xl bg-success/10 p-4 text-sm font-bold text-success">Se o e-mail estiver cadastrado, enviamos as instruções para redefinir a senha.</div>
    <form v-else class="mt-5 space-y-4" @submit.prevent="submit">
      <div><UiLabel>E-mail da conta</UiLabel><UiInput v-model="email" type="email" required /></div>
      <UiButton type="submit" size="lg" class="w-full" :loading="loading">Enviar instruções</UiButton>
    </form>
    <NuxtLink to="/login" class="mt-5 inline-block text-sm font-extrabold text-primary hover:underline">← Voltar ao login</NuxtLink>
  </UiCard>
</template>
