<script setup lang="ts">
import { toast } from 'vue-sonner'

definePageMeta({ layout: 'auth' })
useHead({ title: 'Cadastro — Arca Kids+' })

const auth = useAuthStore()
const f = reactive({ full_name: '', email: '', phone: '', password: '', accept_terms: false })
const loading = ref(false)
const error = ref('')
const termsOpen = ref(false)
const terms = ref('')

async function showTerms() {
  if (!terms.value) terms.value = (await $fetch<{ text: string }>('/api/auth/terms')).text
  termsOpen.value = true
}

async function submit() {
  error.value = ''
  if (!f.accept_terms) { error.value = 'Para continuar, aceite o termo de consentimento.'; return }
  loading.value = true
  try {
    await auth.register({ ...f, email: f.email.trim() })
    toast.success('Cadastro feito! Agora adicione seus filhos.')
    await navigateTo('/familia')
  } catch (e) {
    error.value = apiError(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <UiCard class="p-6 sm:p-8">
    <h1 class="text-2xl font-black">Cadastre sua família 🧡</h1>
    <p class="mb-6 mt-1 text-sm text-muted-foreground">Leva 1 minuto. Os dados ficam criptografados.</p>
    <form class="space-y-4" @submit.prevent="submit">
      <div><UiLabel>Seu nome completo</UiLabel><UiInput v-model="f.full_name" autocomplete="name" required minlength="3" /></div>
      <div><UiLabel>E-mail</UiLabel><UiInput v-model="f.email" type="email" autocomplete="email" required /></div>
      <div><UiLabel>Celular (com DDD)</UiLabel><UiInput v-model="f.phone" type="tel" autocomplete="tel" required placeholder="(11) 91234-5678" /></div>
      <div><UiLabel>Senha (mín. 8 caracteres)</UiLabel><CorePasswordInput v-model="f.password" autocomplete="new-password" required minlength="8" /></div>
      <label class="flex cursor-pointer items-start gap-3 rounded-xl bg-accent/60 p-3 text-sm">
        <input v-model="f.accept_terms" type="checkbox" class="mt-1 h-5 w-5 accent-[hsl(var(--primary))]">
        <span>Li e concordo com o <button type="button" class="font-extrabold text-primary underline" @click="showTerms">termo de consentimento</button> para tratamento dos dados meus e de meus filhos.</span>
      </label>
      <p v-if="error" role="alert" class="rounded-xl bg-destructive/10 px-3 py-2 text-sm font-bold text-destructive">{{ error }}</p>
      <UiButton type="submit" size="lg" class="w-full" :loading="loading">Criar conta</UiButton>
    </form>
    <p class="mt-5 text-center text-sm text-muted-foreground">Já tem conta? <NuxtLink to="/login" class="font-extrabold text-primary hover:underline">Entrar</NuxtLink></p>
  </UiCard>
  <UiDialog v-model="termsOpen" title="Termo de consentimento"><pre class="whitespace-pre-wrap font-sans text-sm leading-relaxed">{{ terms }}</pre></UiDialog>
</template>
