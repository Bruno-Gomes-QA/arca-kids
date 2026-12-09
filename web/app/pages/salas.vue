<script setup lang="ts">
import { DoorOpen, Pencil, Plus } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['ROOM_READ'] })
useHead({ title: 'Salas — Arca Kids+' })

interface Room { room_id: number; name: string; min_age_months: number; max_age_months: number; capacity: number; color: string; active: boolean }
const auth = useAuthStore()
const { api } = useApi()
const rooms = ref<Room[]>([])
const open = ref(false)
const editing = ref<number | null>(null)
const saving = ref(false)
const form = reactive({ name: '', min_age_months: 0, max_age_months: 23, capacity: 10, color: 'blue', active: true })

const load = async () => { rooms.value = await api<Room[]>('/rooms') }
onMounted(load)

function openNew() { editing.value = null; Object.assign(form, { name: '', min_age_months: 0, max_age_months: 23, capacity: 10, color: 'blue', active: true }); open.value = true }
function openEdit(r: Room) { editing.value = r.room_id; Object.assign(form, r); open.value = true }

async function save() {
  saving.value = true
  const body = { name: form.name, min_age_months: Number(form.min_age_months), max_age_months: Number(form.max_age_months), capacity: Number(form.capacity), color: form.color, active: form.active }
  try {
    await api(editing.value ? `/rooms/${editing.value}` : '/rooms', { method: editing.value ? 'PUT' : 'POST', body })
    open.value = false
    toast.success('Sala salva.')
    await load()
  } catch (e) { toast.error(apiError(e)) } finally { saving.value = false }
}
</script>

<template>
  <div>
    <CorePageHeader title="Salas" subtitle="A sala é escolhida automaticamente pela idade da criança." :icon="DoorOpen">
      <UiButton v-if="auth.can('ROOM_MANAGE')" @click="openNew"><Plus class="h-4 w-4" />Nova sala</UiButton>
    </CorePageHeader>
    <CoreEmptyState v-if="!rooms.length" title="Nenhuma sala cadastrada" hint="Crie salas com faixa etária e capacidade." :icon="DoorOpen" />
    <div v-else class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <UiCard v-for="r in rooms" :key="r.room_id" :class="cn('overflow-hidden', !r.active && 'opacity-60')">
        <div :class="cn('flex items-center justify-between px-4 py-3', ROOM_COLORS[r.color]?.soft)">
          <div class="flex items-center gap-2"><span :class="cn('h-3 w-3 rounded-full', ROOM_COLORS[r.color]?.dot)" /><span class="font-black">{{ r.name }}</span></div>
          <UiButton v-if="auth.can('ROOM_MANAGE')" variant="ghost" size="icon" :aria-label="`Editar ${r.name}`" @click="openEdit(r)"><Pencil class="h-4 w-4" /></UiButton>
        </div>
        <div class="space-y-1 p-4 text-sm">
          <div><span class="text-muted-foreground">Idade:</span> <b>{{ ageLabel(r.min_age_months) }} a {{ ageLabel(r.max_age_months) }}</b></div>
          <div><span class="text-muted-foreground">Capacidade:</span> <b>{{ r.capacity }} crianças</b></div>
          <UiBadge :tone="r.active ? 'success' : 'neutral'">{{ r.active ? 'Ativa' : 'Inativa' }}</UiBadge>
        </div>
      </UiCard>
    </div>
    <UiDialog v-model="open" :title="editing ? 'Editar sala' : 'Nova sala'" description="Idades em meses (ex.: 24 = 2 anos).">
      <form id="room-form" class="space-y-4" @submit.prevent="save">
        <div><UiLabel>Nome</UiLabel><UiInput v-model="form.name" required minlength="2" /></div>
        <div class="grid grid-cols-2 gap-3">
          <div><UiLabel>Idade mínima (meses)</UiLabel><UiInput v-model="form.min_age_months" type="number" min="0" max="216" required /></div>
          <div><UiLabel>Idade máxima (meses)</UiLabel><UiInput v-model="form.max_age_months" type="number" min="0" max="216" required /></div>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div><UiLabel>Capacidade</UiLabel><UiInput v-model="form.capacity" type="number" min="1" required /></div>
          <div><UiLabel>Cor</UiLabel><UiSelect v-model="form.color"><option v-for="(c, k) in ROOM_COLORS" :key="k" :value="k">{{ c.label }}</option></UiSelect></div>
        </div>
        <label class="flex items-center gap-2 text-sm font-bold"><input v-model="form.active" type="checkbox" class="h-5 w-5 accent-[hsl(var(--primary))]">Sala ativa</label>
      </form>
      <template #footer><UiButton variant="outline" @click="open = false">Cancelar</UiButton><UiButton type="submit" form="room-form" :loading="saving">Salvar</UiButton></template>
    </UiDialog>
  </div>
</template>
