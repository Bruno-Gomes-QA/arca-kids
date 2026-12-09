<script setup lang="ts">
import { useIntervalFn } from '@vueuse/core'
import { Activity, CheckCircle2, Clock, LogOut as OutIcon, Phone, TriangleAlert, Users } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['ATTENDANCE_READ'] })
useHead({ title: 'Painel ao vivo — Arca Kids+' })

interface Att { attendance_id: number; status: string; room_id: number | null; room_name: string | null; needs_room: boolean; child_name: string; age_months: number; notes: string | null; guardian_name: string; guardian_phone: string | null; checked_in_at: string | null; checked_out_at: string | null }
interface RoomSum { room_id: number | null; room_name: string; capacity: number | null; waiting: number; present: number; picked_up: number; full: boolean }
interface Summary { rooms: RoomSum[]; total_waiting: number; total_present: number; total_picked_up: number; pending_pickup_after_close: number }
interface Room { room_id: number; name: string; active: boolean; color: string }

const auth = useAuthStore()
const { api } = useApi()
const { events, selectedId, selected, load: loadEvents } = useEvents()
const atts = ref<Att[]>([])
const summary = ref<Summary | null>(null)
const rooms = ref<Room[]>([])
const busyId = ref<number | null>(null)
const showDone = ref(false)

async function refresh() {
  if (!selectedId.value) return
  const [a, s] = await Promise.all([
    api<Att[]>(`/events/${selectedId.value}/attendance`),
    api<Summary>(`/events/${selectedId.value}/summary`),
  ])
  atts.value = a
  summary.value = s
}
onMounted(async () => {
  await loadEvents()
  if (auth.can('ROOM_READ')) rooms.value = (await api<Room[]>('/rooms')).filter((r) => r.active)
  await refresh()
})
watch(selectedId, refresh)
useIntervalFn(() => { refresh().catch(() => {}) }, 7000)

const needsRoom = computed(() => atts.value.filter((a) => a.needs_room))
const roomColor = (id: number | null) => ROOM_COLORS[rooms.value.find((r) => r.room_id === id)?.color ?? 'blue'] ?? ROOM_COLORS.blue!
const groups = computed(() => (summary.value?.rooms ?? []).filter((r) => r.room_id !== null).map((r) => ({
  room: r, list: atts.value.filter((a) => a.room_id === r.room_id && (showDone.value || a.status !== 'RETIRADO')),
})))

async function act(a: Att, path: string, body?: object, ok = 'Feito!') {
  busyId.value = a.attendance_id
  try { await api(`/attendance/${a.attendance_id}/${path}`, { method: 'POST', body }); toast.success(ok); await refresh() }
  catch (e) { toast.error(apiError(e)) } finally { busyId.value = null }
}
const confirm = (a: Att) => act(a, 'confirm', undefined, `${a.child_name} entrou na sala.`)
const move = (a: Att, roomId: string) => roomId && act(a, 'room', { room_id: Number(roomId) }, 'Sala atualizada.')
</script>

<template>
  <div>
    <CorePageHeader title="Painel ao vivo" subtitle="Quem chegou, onde está e quem já saiu." :icon="Activity">
      <UiSelect v-model="selectedId" class="min-w-56">
        <option v-for="e in events" :key="e.event_id" :value="e.event_id">{{ e.name }} {{ e.status === 'ABERTO' ? '· aberto' : '· encerrado' }}</option>
      </UiSelect>
    </CorePageHeader>

    <CoreEmptyState v-if="!events.length" title="Nenhum culto ainda" hint="Abra um culto para começar a receber check-ins." :icon="Users">
      <UiButton v-if="auth.can('EVENT_MANAGE')" class="mt-2" @click="navigateTo('/cultos')">Abrir culto</UiButton>
    </CoreEmptyState>

    <template v-else-if="summary && selected">
      <UiCard v-if="selected.status === 'ABERTO'" class="mb-5 flex flex-wrap items-center justify-between gap-4 border-brand-sun bg-brand-sun/15 p-4">
        <div><div class="text-xs font-extrabold uppercase tracking-wider text-muted-foreground">Código do culto — mostre na recepção</div><div class="text-4xl font-black tracking-[.3em]">{{ selected.checkin_code }}</div></div>
        <div class="text-sm text-muted-foreground">Os pais digitam este código no celular para pedir o check-in.</div>
      </UiCard>
      <div v-else-if="summary.pending_pickup_after_close" class="mb-5 flex items-center gap-3 rounded-2xl border-2 border-destructive/40 bg-destructive/10 p-4 font-bold text-destructive">
        <TriangleAlert class="h-5 w-5" />Culto encerrado: {{ summary.pending_pickup_after_close }} criança(s) ainda não retirada(s).
      </div>

      <div class="mb-6 grid gap-3 sm:grid-cols-3">
        <CoreStatCard label="Aguardando confirmação" :value="summary.total_waiting" tone="sun" :icon="Clock" />
        <CoreStatCard label="Na sala agora" :value="summary.total_present" tone="mint" :icon="CheckCircle2" />
        <CoreStatCard label="Já retiradas" :value="summary.total_picked_up" tone="blue" :icon="OutIcon" />
      </div>

      <section v-if="needsRoom.length" class="mb-6 rounded-2xl border-2 border-warning bg-warning/10 p-4">
        <h2 class="mb-3 flex items-center gap-2 font-extrabold"><TriangleAlert class="h-5 w-5 text-warning" />Sem sala disponível — escolha manualmente</h2>
        <div class="space-y-2">
          <div v-for="a in needsRoom" :key="a.attendance_id" class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-card p-3">
            <div><span class="font-extrabold">{{ a.child_name }}</span> <span class="text-sm text-muted-foreground">{{ ageLabel(a.age_months) }}</span></div>
            <UiSelect class="w-48" model-value="" @update:model-value="(v) => move(a, String(v))"><option value="">Escolher sala…</option><option v-for="r in rooms" :key="r.room_id" :value="r.room_id">{{ r.name }}</option></UiSelect>
          </div>
        </div>
      </section>

      <div class="mb-3 flex items-center justify-end"><label class="flex cursor-pointer items-center gap-2 text-sm font-bold"><input v-model="showDone" type="checkbox" class="h-4 w-4 accent-[hsl(var(--primary))]">Mostrar já retiradas</label></div>

      <div class="grid gap-4 lg:grid-cols-2">
        <UiCard v-for="g in groups" :key="g.room.room_id!" :class="cn('overflow-hidden', g.room.full && 'ring-2 ring-destructive/50')">
          <div :class="cn('flex items-center justify-between px-4 py-3', roomColor(g.room.room_id).soft)">
            <div class="flex items-center gap-2"><span :class="cn('h-3 w-3 rounded-full', roomColor(g.room.room_id).dot)" /><span class="font-black">{{ g.room.room_name }}</span></div>
            <div class="flex items-center gap-2 text-sm font-extrabold">
              <UiBadge v-if="g.room.full" tone="danger">Lotada</UiBadge>
              {{ g.room.waiting + g.room.present }}<span v-if="g.room.capacity" class="text-muted-foreground">/{{ g.room.capacity }}</span>
            </div>
          </div>
          <div v-if="!g.list.length" class="px-4 py-6 text-center text-sm text-muted-foreground">Sala vazia</div>
          <ul v-else class="divide-y-2 divide-border">
            <li v-for="a in g.list" :key="a.attendance_id" class="space-y-2 p-4">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <div class="font-extrabold leading-tight">{{ a.child_name }} <span class="text-sm font-semibold text-muted-foreground">· {{ ageLabel(a.age_months) }}</span></div>
                  <div class="text-xs text-muted-foreground">{{ a.guardian_name }}<template v-if="a.guardian_phone"> · <Phone class="inline h-3 w-3" /> {{ formatPhone(a.guardian_phone) }}</template></div>
                </div>
                <UiBadge :tone="a.status === 'PRESENTE' ? 'success' : a.status === 'RETIRADO' ? 'neutral' : 'warning'">{{ a.status === 'PRESENTE' ? 'Presente' : a.status === 'RETIRADO' ? 'Retirado' : 'Aguardando' }}</UiBadge>
              </div>
              <UiBadge v-if="a.notes" tone="danger"><TriangleAlert class="h-3 w-3" />{{ a.notes }}</UiBadge>
              <div v-if="a.status !== 'RETIRADO' && auth.can('ATTENDANCE_WRITE')" class="flex flex-wrap items-center gap-2">
                <UiButton v-if="a.status === 'AGUARDANDO'" size="sm" variant="success" :loading="busyId === a.attendance_id" @click="confirm(a)"><CheckCircle2 class="h-4 w-4" />Confirmar entrada</UiButton>
                <UiSelect class="h-9 w-40 text-xs" model-value="" @update:model-value="(v) => move(a, String(v))"><option value="">Trocar sala…</option><option v-for="r in rooms.filter((x) => x.room_id !== a.room_id)" :key="r.room_id" :value="r.room_id">{{ r.name }}</option></UiSelect>
              </div>
              <div v-else-if="a.checked_out_at" class="text-xs text-muted-foreground">Saiu às {{ timeLabel(a.checked_out_at) }}</div>
            </li>
          </ul>
        </UiCard>
      </div>
    </template>
  </div>
</template>
