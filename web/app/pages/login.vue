<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useHead({ title: 'Entrar — Arca Kids+' })

const auth = useAuthStore()
const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await auth.login(email.value.trim(), password.value)
    await navigateTo(auth.homePath())
  } catch (e) {
    error.value = apiError(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <UiCard class="p-6 sm:p-8">
    <img src="/logo.svg" alt="Arca Kids+" class="mx-auto mb-6 h-36 w-auto sm:h-44">
    <h1 class="text-2xl font-black">Bem-vindo(a)! 👋</h1>
    <p class="mb-6 mt-1 text-sm text-muted-foreground">Entre para fazer o check-in dos pequenos ou operar o culto.</p>
    <form class="space-y-4" @submit.prevent="submit">
      <div><UiLabel>E-mail</UiLabel><UiInput v-model="email" type="email" autocomplete="username" required placeholder="voce@email.com" /></div>
      <div><UiLabel>Senha</UiLabel><CorePasswordInput v-model="password" autocomplete="current-password" required /></div>
      <p v-if="error" role="alert" class="rounded-xl bg-destructive/10 px-3 py-2 text-sm font-bold text-destructive">{{ error }}</p>
      <UiButton type="submit" size="lg" class="w-full" :loading="loading">Entrar</UiButton>
    </form>
    <div class="mt-5 flex flex-col items-center gap-2 text-sm">
      <NuxtLink to="/esqueci-senha" class="font-bold text-primary hover:underline">Esqueci minha senha</NuxtLink>
      <span class="text-muted-foreground">Primeira vez? <NuxtLink to="/cadastro" class="font-extrabold text-primary hover:underline">Cadastre sua família</NuxtLink></span>
    </div>
  </UiCard>
</template>
