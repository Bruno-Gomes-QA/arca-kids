<script setup lang="ts">
import { Baby, Pencil, Plus, Trash2, TriangleAlert } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['GUARDIAN_SELF'] })
useHead({ title: 'Meus filhos — Arca Kids+' })

interface Child { child_id: number; name: string; birth_date: string; age_months: number; notes: string | null }
const { api } = useApi()
const children = ref<Child[]>([])
const loading = ref(true)
const open = ref(false)
const saving = ref(false)
const editing = ref<number | null>(null)
const form = reactive({ name: '', birth_date: '', notes: '' })
const delTarget = ref<Child | null>(null)
const delOpen = ref(false)

async function load() {
  children.value = await api<Child[]>('/me/children')
  loading.value = false
}
onMounted(load)

function openNew() { editing.value = null; Object.assign(form, { name: '', birth_date: '', notes: '' }); open.value = true }
function openEdit(c: Child) { editing.value = c.child_id; Object.assign(form, { name: c.name, birth_date: c.birth_date, notes: c.notes ?? '' }); open.value = true }

async function save() {
  saving.value = true
  try {
    const body = { name: form.name, birth_date: form.birth_date, notes: form.notes || null }
    if (editing.value) await api(`/me/children/${editing.value}`, { method: 'PUT', body })
    else await api('/me/children', { method: 'POST', body })
    toast.success('Salvo!')
    open.value = false
    await load()
  } catch (e) { toast.error(apiError(e)) } finally { saving.value = false }
}

async function remove() {
  if (!delTarget.value) return
  try {
    await api(`/me/children/${delTarget.value.child_id}`, { method: 'DELETE' })
    toast.success('Cadastro removido.')
    delOpen.value = false
    await load()
  } catch (e) { toast.error(apiError(e)) }
}
</script>

<template>
  <div>
    <CorePageHeader title="Meus filhos" subtitle="Cadastre uma vez; o check-in é só um toque." :icon="Baby">
      <UiButton @click="openNew"><Plus class="h-4 w-4" />Adicionar filho</UiButton>
    </CorePageHeader>

    <div v-if="loading" class="text-muted-foreground">Carregando…</div>
    <CoreEmptyState v-else-if="!children.length" title="Nenhum filho cadastrado ainda" hint="Adicione seus filhos para poder fazer o check-in nos cultos." :icon="Baby">
      <UiButton class="mt-2" @click="openNew"><Plus class="h-4 w-4" />Adicionar filho</UiButton>
    </CoreEmptyState>
    <div v-else class="grid gap-4 sm:grid-cols-2">
      <UiCard v-for="c in children" :key="c.child_id" class="p-5">
        <div class="flex items-start justify-between gap-3">
          <div class="flex items-center gap-3">
            <div class="grid h-12 w-12 place-items-center rounded-2xl bg-brand-sun/30 text-2xl">🧒</div>
            <div><div class="text-lg font-extrabold leading-tight">{{ c.name }}</div><div class="text-sm text-muted-foreground">{{ ageLabel(c.age_months) }}</div></div>
          </div>
          <div class="flex gap-1">
            <UiButton variant="ghost" size="icon" :aria-label="`Editar ${c.name}`" @click="openEdit(c)"><Pencil class="h-4 w-4" /></UiButton>
            <UiButton variant="ghost" size="icon" :aria-label="`Excluir ${c.name}`" @click="delTarget = c; delOpen = true"><Trash2 class="h-4 w-4 text-destructive" /></UiButton>
          </div>
        </div>
        <UiBadge v-if="c.notes" tone="warning" class="mt-3"><TriangleAlert class="h-3 w-3" />{{ c.notes }}</UiBadge>
      </UiCard>
    </div>

    <UiDialog v-model="open" :title="editing ? 'Editar filho' : 'Novo filho'" description="Esses dados ficam criptografados.">
      <form id="child-form" class="space-y-4" @submit.prevent="save">
        <div><UiLabel>Nome da criança</UiLabel><UiInput v-model="form.name" required minlength="2" /></div>
        <div><UiLabel>Data de nascimento</UiLabel><UiInput v-model="form.birth_date" type="date" required :max="new Date().toISOString().slice(0, 10)" /></div>
        <div><UiLabel>Alergias ou cuidados (opcional)</UiLabel><UiTextarea v-model="form.notes" placeholder="Ex.: alergia a amendoim" /></div>
      </form>
      <template #footer>
        <UiButton variant="outline" @click="open = false">Cancelar</UiButton>
        <UiButton type="submit" form="child-form" :loading="saving">Salvar</UiButton>
      </template>
    </UiDialog>
    <CoreConfirmDialog v-model="delOpen" danger title="Excluir cadastro?" :description="`Remover ${delTarget?.name} apaga também o histórico de presença. Não dá para desfazer.`" confirm-label="Excluir" @confirm="remove" />
  </div>
</template>
