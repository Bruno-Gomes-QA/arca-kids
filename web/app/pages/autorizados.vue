<script setup lang="ts">
import { Plus, Trash2, UserCheck } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['GUARDIAN_SELF'] })
useHead({ title: 'Autorizados — Arca Kids+' })

interface Pickup { pickup_id: number; name: string; phone: string | null }
const { api } = useApi()
const items = ref<Pickup[]>([])
const open = ref(false)
const saving = ref(false)
const form = reactive({ name: '', phone: '' })

const load = async () => { items.value = await api<Pickup[]>('/me/pickups') }
onMounted(load)

async function save() {
  saving.value = true
  try {
    await api('/me/pickups', { method: 'POST', body: { name: form.name, phone: form.phone || null } })
    Object.assign(form, { name: '', phone: '' })
    open.value = false
    toast.success('Pessoa autorizada adicionada.')
    await load()
  } catch (e) { toast.error(apiError(e)) } finally { saving.value = false }
}
async function remove(p: Pickup) {
  try { await api(`/me/pickups/${p.pickup_id}`, { method: 'DELETE' }); await load() } catch (e) { toast.error(apiError(e)) }
}
</script>

<template>
  <div>
    <CorePageHeader title="Quem pode retirar" subtitle="Além de você, estas pessoas podem buscar seus filhos (precisam do código)." :icon="UserCheck">
      <UiButton @click="open = true"><Plus class="h-4 w-4" />Autorizar pessoa</UiButton>
    </CorePageHeader>
    <CoreEmptyState v-if="!items.length" title="Só você pode retirar por enquanto" hint="Adicione avós, tios ou outra pessoa de confiança." :icon="UserCheck" />
    <div v-else class="grid gap-3 sm:grid-cols-2">
      <UiCard v-for="p in items" :key="p.pickup_id" class="flex items-center justify-between p-4">
        <div><div class="font-extrabold">{{ p.name }}</div><div class="text-sm text-muted-foreground">{{ formatPhone(p.phone) || 'sem telefone' }}</div></div>
        <UiButton variant="ghost" size="icon" :aria-label="`Remover ${p.name}`" @click="remove(p)"><Trash2 class="h-4 w-4 text-destructive" /></UiButton>
      </UiCard>
    </div>
    <UiDialog v-model="open" title="Autorizar pessoa">
      <form id="pk-form" class="space-y-4" @submit.prevent="save">
        <div><UiLabel>Nome completo</UiLabel><UiInput v-model="form.name" required minlength="2" /></div>
        <div><UiLabel>Telefone (opcional)</UiLabel><UiInput v-model="form.phone" type="tel" /></div>
      </form>
      <template #footer><UiButton variant="outline" @click="open = false">Cancelar</UiButton><UiButton type="submit" form="pk-form" :loading="saving">Adicionar</UiButton></template>
    </UiDialog>
  </div>
</template>
