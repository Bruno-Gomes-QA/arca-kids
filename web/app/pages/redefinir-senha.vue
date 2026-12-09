<script setup lang="ts">
definePageMeta({ layout: 'auth' })
const route = useRoute()
const password = ref('')
const loading = ref(false)
const error = ref('')
const done = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await $fetch('/api/auth/reset-password', { method: 'POST', body: { token: String(route.query.token ?? ''), new_password: password.value } })
    done.value = true
  } catch (e) {
    error.value = apiError(e)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <UiCard class="p-6 sm:p-8">
    <h1 class="text-2xl font-black">Nova senha</h1>
    <div v-if="done" class="mt-4 space-y-4"><div class="rounded-xl bg-success/10 p-4 text-sm font-bold text-success">Senha atualizada! 🎉</div><UiButton class="w-full" @click="navigateTo('/login')">Ir para o login</UiButton></div>
    <form v-else class="mt-5 space-y-4" @submit.prevent="submit">
      <div><UiLabel>Nova senha (mín. 8 caracteres)</UiLabel><CorePasswordInput v-model="password" required minlength="8" autocomplete="new-password" /></div>
      <p v-if="error" role="alert" class="rounded-xl bg-destructive/10 px-3 py-2 text-sm font-bold text-destructive">{{ error }}</p>
      <UiButton type="submit" size="lg" class="w-full" :loading="loading">Salvar senha</UiButton>
    </form>
  </UiCard>
</template>
