<script setup lang="ts">
import { CalendarDays, Plus, XCircle } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['EVENT_READ'] })
useHead({ title: 'Cultos — Arca Kids+' })

const auth = useAuthStore()
const { api } = useApi()
const { events, load } = useEvents()
const open = ref(false)
const name = ref('Culto de Domingo')
const saving = ref(false)
const closeTarget = ref<ServiceEvent | null>(null)
const closeOpen = ref(false)

onMounted(load)

async function create() {
  saving.value = true
  try {
    await api('/events', { method: 'POST', body: { name: name.value } })
    open.value = false
    toast.success('Culto aberto! Mostre o código na recepção.')
    await load()
  } catch (e) { toast.error(apiError(e)) } finally { saving.value = false }
}
async function close() {
  if (!closeTarget.value) return
  try {
    await api(`/events/${closeTarget.value.event_id}/close`, { method: 'POST' })
    closeOpen.value = false
    toast.success('Culto encerrado.')
    await load()
  } catch (e) { toast.error(apiError(e)) }
}
</script>

<template>
  <div>
    <CorePageHeader title="Cultos" subtitle="Abra o culto para liberar os check-ins." :icon="CalendarDays">
      <UiButton v-if="auth.can('EVENT_MANAGE')" @click="open = true"><Plus class="h-4 w-4" />Abrir culto</UiButton>
    </CorePageHeader>
    <CoreEmptyState v-if="!events.length" title="Nenhum culto registrado" :icon="CalendarDays" />
    <div v-else class="grid gap-3">
      <UiCard v-for="e in events" :key="e.event_id" class="flex flex-wrap items-center justify-between gap-4 p-4">
        <div>
          <div class="flex items-center gap-2"><span class="font-extrabold">{{ e.name }}</span><UiBadge :tone="e.status === 'ABERTO' ? 'success' : 'neutral'">{{ e.status === 'ABERTO' ? 'Aberto' : 'Encerrado' }}</UiBadge></div>
          <div class="text-sm text-muted-foreground">{{ dateTimeLabel(e.starts_at) }}</div>
        </div>
        <div class="flex items-center gap-3">
          <div v-if="e.status === 'ABERTO'" class="rounded-xl bg-brand-sun/25 px-4 py-2 text-center"><div class="text-[10px] font-extrabold uppercase text-muted-foreground">Código</div><div class="text-2xl font-black tracking-[.25em]">{{ e.checkin_code }}</div></div>
          <UiButton v-if="e.status === 'ABERTO' && auth.can('EVENT_MANAGE')" variant="outline" size="sm" @click="closeTarget = e; closeOpen = true"><XCircle class="h-4 w-4" />Encerrar</UiButton>
        </div>
      </UiCard>
    </div>
    <UiDialog v-model="open" title="Abrir culto" description="Um código de 6 números será gerado para a recepção.">
      <form id="ev-form" @submit.prevent="create"><UiLabel>Nome do culto</UiLabel><UiInput v-model="name" required minlength="2" /></form>
      <template #footer><UiButton variant="outline" @click="open = false">Cancelar</UiButton><UiButton type="submit" form="ev-form" :loading="saving">Abrir</UiButton></template>
    </UiDialog>
    <CoreConfirmDialog v-model="closeOpen" title="Encerrar culto?" description="Pedidos ainda não confirmados serão cancelados. Quem já está na sala continua podendo ser retirado." confirm-label="Encerrar" @confirm="close" />
  </div>
</template>
