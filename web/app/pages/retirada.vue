<script setup lang="ts">
import { LogOut, Search, ShieldAlert } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['ATTENDANCE_WRITE'] })
useHead({ title: 'Retirada — Arca Kids+' })

interface Att { attendance_id: number; room_name: string | null; child_name: string; age_months: number; notes: string | null; guardian_name: string; guardian_phone: string | null }
interface Lookup { attendance: Att; allowed_pickup_names: string[] }

const { api } = useApi()
const { events, selectedId, load } = useEvents()
const code = ref('')
const found = ref<Lookup | null>(null)
const who = ref('')
const searching = ref(false)
const confirming = ref(false)
const error = ref('')
const done = ref<string | null>(null)

onMounted(load)
watch(selectedId, reset)

function reset() { found.value = null; who.value = ''; error.value = '' }

async function search() {
  reset()
  done.value = null
  if (!selectedId.value) return
  searching.value = true
  try {
    found.value = await api<Lookup>(`/events/${selectedId.value}/lookup`, { query: { code: code.value } })
    who.value = found.value.allowed_pickup_names[0] ?? ''
  } catch (e) { error.value = apiError(e) } finally { searching.value = false }
}

async function checkout() {
  if (!found.value) return
  confirming.value = true
  try {
    await api(`/attendance/${found.value.attendance.attendance_id}/checkout`, { method: 'POST', body: { code: code.value, picked_up_by: who.value } })
    done.value = found.value.attendance.child_name
    toast.success(`${done.value} entregue a ${who.value}.`)
    code.value = ''
    reset()
  } catch (e) { toast.error(apiError(e)) } finally { confirming.value = false }
}
</script>

<template>
  <div class="mx-auto max-w-xl">
    <CorePageHeader title="Retirada" subtitle="Peça o código de 4 números ao responsável." :icon="LogOut" />
    <UiCard class="p-5 sm:p-6">
      <div class="mb-4"><UiLabel>Culto</UiLabel>
        <UiSelect v-model="selectedId"><option v-for="e in events" :key="e.event_id" :value="e.event_id">{{ e.name }} {{ e.status === 'ABERTO' ? '· aberto' : '· encerrado' }}</option></UiSelect>
      </div>
      <form class="space-y-4" @submit.prevent="search">
        <div><UiLabel>Código de retirada</UiLabel><UiInput v-model="code" inputmode="numeric" maxlength="4" autocomplete="off" placeholder="0000" class="h-20 text-center text-5xl font-black tracking-[.4em]" required /></div>
        <UiButton type="submit" size="lg" class="w-full" :loading="searching" :disabled="code.length !== 4"><Search class="h-5 w-5" />Buscar criança</UiButton>
      </form>
      <p v-if="error" role="alert" class="mt-4 rounded-xl bg-destructive/10 px-3 py-2 text-sm font-bold text-destructive">{{ error }}</p>
      <p v-if="done" class="mt-4 rounded-xl bg-success/10 px-3 py-2 text-sm font-bold text-success">✅ {{ done }} foi entregue com sucesso.</p>
    </UiCard>

    <UiCard v-if="found" class="mt-5 animate-pop-in overflow-hidden border-primary">
      <div class="bg-accent p-5">
        <div class="text-2xl font-black">{{ found.attendance.child_name }}</div>
        <div class="text-sm font-bold text-muted-foreground">{{ ageLabel(found.attendance.age_months) }} · {{ found.attendance.room_name }}</div>
        <UiBadge v-if="found.attendance.notes" tone="danger" class="mt-2"><ShieldAlert class="h-3 w-3" />{{ found.attendance.notes }}</UiBadge>
      </div>
      <div class="space-y-4 p-5">
        <div class="text-sm"><span class="text-muted-foreground">Responsável:</span> <b>{{ found.attendance.guardian_name }}</b><template v-if="found.attendance.guardian_phone"> · {{ formatPhone(found.attendance.guardian_phone) }}</template></div>
        <div><UiLabel>Quem está retirando? (confira o documento)</UiLabel>
          <UiSelect v-model="who"><option v-for="n in found.allowed_pickup_names" :key="n" :value="n">{{ n }}</option></UiSelect>
        </div>
        <UiButton size="lg" variant="success" class="w-full" :loading="confirming" @click="checkout">Entregar criança</UiButton>
      </div>
    </UiCard>
  </div>
</template>
