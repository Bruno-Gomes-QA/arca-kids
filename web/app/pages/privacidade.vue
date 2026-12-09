<script setup lang="ts">
import { Download, ShieldCheck, Trash2 } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['GUARDIAN_SELF'] })
useHead({ title: 'Privacidade — Arca Kids+' })

const { api } = useApi()
const auth = useAuthStore()
const confirmText = ref('')
const delOpen = ref(false)
const deleting = ref(false)

async function exportData() {
  try {
    const data = await api('/me/export')
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }))
    const a = Object.assign(document.createElement('a'), { href: url, download: 'meus-dados-arca-kids.json' })
    a.click()
    URL.revokeObjectURL(url)
  } catch (e) { toast.error(apiError(e)) }
}

async function deleteAll() {
  deleting.value = true
  try {
    await api('/me', { method: 'DELETE' })
    auth.clear()
    toast.success('Todos os seus dados foram excluídos.')
    await navigateTo('/login')
  } catch (e) { toast.error(apiError(e)) } finally { deleting.value = false }
}
</script>

<template>
  <div class="max-w-2xl">
    <CorePageHeader title="Privacidade e dados" subtitle="Você manda nos seus dados (LGPD)." :icon="ShieldCheck" />
    <UiCard class="mb-4 p-5 text-sm leading-relaxed">
      <p class="mb-2 font-extrabold">Como cuidamos dos dados</p>
      <ul class="list-disc space-y-1 pl-5 text-muted-foreground">
        <li>Nomes, telefone e nascimento ficam <b>criptografados</b> no banco.</li>
        <li>Guardamos só o necessário: sem CPF, sem endereço, sem fotos.</li>
        <li>Registros de presença são <b>apagados automaticamente após 30 dias</b>.</li>
        <li>Só a equipe autorizada vê os dados, e somente durante o culto.</li>
      </ul>
    </UiCard>
    <div class="grid gap-4 sm:grid-cols-2">
      <UiCard class="p-5"><Download class="mb-2 h-6 w-6 text-primary" /><div class="font-extrabold">Baixar meus dados</div><p class="mb-4 mt-1 text-sm text-muted-foreground">Um arquivo com tudo o que temos sobre você e seus filhos.</p><UiButton variant="outline" @click="exportData">Baixar (.json)</UiButton></UiCard>
      <UiCard class="border-destructive/40 p-5"><Trash2 class="mb-2 h-6 w-6 text-destructive" /><div class="font-extrabold">Excluir tudo</div><p class="mb-4 mt-1 text-sm text-muted-foreground">Remove sua conta, filhos, autorizados e histórico. Sem volta.</p><UiButton variant="destructive" @click="delOpen = true">Excluir meus dados</UiButton></UiCard>
    </div>
    <UiDialog v-model="delOpen" title="Excluir todos os dados?" description="Esta ação é permanente. Digite EXCLUIR para confirmar.">
      <UiInput v-model="confirmText" placeholder="EXCLUIR" />
      <template #footer>
        <UiButton variant="outline" @click="delOpen = false">Cancelar</UiButton>
        <UiButton variant="destructive" :disabled="confirmText !== 'EXCLUIR'" :loading="deleting" @click="deleteAll">Excluir definitivamente</UiButton>
      </template>
    </UiDialog>
  </div>
</template>
