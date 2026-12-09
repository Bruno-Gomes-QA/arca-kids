<script setup lang="ts">
import { useIntervalFn } from '@vueuse/core'
import { CheckCircle2, Clock, DoorOpen, MapPin } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['GUARDIAN_SELF'] })
useHead({ title: 'Estou na igreja — Arca Kids+' })

interface Child { child_id: number; name: string; age_months: number }
interface Att { attendance_id: number; event_name: string; child_id: number; child_name: string; room_name: string | null; status: string; pickup_code: string }

const { api } = useApi()
const children = ref<Child[]>([])
const current = ref<Att[]>([])
const code = ref('')
const selected = ref<number[]>([])
const sending = ref(false)

const busy = computed(() => new Set(current.value.map((a) => a.child_id)))
const available = computed(() => children.value.filter((c) => !busy.value.has(c.child_id)))

async function loadCurrent() { current.value = await api<Att[]>('/me/attendance') }
async function loadAll() {
  children.value = await api<Child[]>('/me/children')
  await loadCurrent()
  selected.value = available.value.map((c) => c.child_id)
}
onMounted(loadAll)
useIntervalFn(() => { loadCurrent().catch(() => {}) }, 6000)

async function send() {
  if (!/^\d{6}$/.test(code.value)) { toast.error('O código do culto tem 6 números.'); return }
  sending.value = true
  try {
    await api('/me/checkin', { method: 'POST', body: { event_code: code.value, child_ids: selected.value } })
    toast.success('Pronto! Mostre o código de retirada na saída.')
    code.value = ''
    await loadAll()
  } catch (e) { toast.error(apiError(e)) } finally { sending.value = false }
}

async function cancel(a: Att) {
  try { await api(`/me/attendance/${a.attendance_id}/cancel`, { method: 'POST' }); await loadAll() } catch (e) { toast.error(apiError(e)) }
}
</script>

<template>
  <div>
    <CorePageHeader title="Estou na igreja" subtitle="Digite o código do culto (está na recepção) e escolha quem vai para a sala." :icon="MapPin" />

    <section v-if="current.length" class="mb-8 space-y-4">
      <h2 class="text-sm font-extrabold uppercase tracking-wider text-muted-foreground">Seus filhos hoje</h2>
      <UiCard v-for="a in current" :key="a.attendance_id" class="overflow-hidden">
        <div class="flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <div class="text-xl font-black">{{ a.child_name }}</div>
            <div class="mt-1 flex flex-wrap items-center gap-2">
              <UiBadge :tone="a.status === 'PRESENTE' ? 'success' : 'warning'">
                <component :is="a.status === 'PRESENTE' ? CheckCircle2 : Clock" class="h-3 w-3" />
                {{ a.status === 'PRESENTE' ? 'Na sala' : 'Aguardando a equipe' }}
              </UiBadge>
              <UiBadge tone="info"><DoorOpen class="h-3 w-3" />{{ a.room_name ?? 'Sala a definir pela equipe' }}</UiBadge>
            </div>
            <p class="mt-2 text-xs text-muted-foreground">{{ a.event_name }}</p>
          </div>
          <div class="rounded-2xl bg-brand-sun/25 px-6 py-3 text-center">
            <div class="text-[11px] font-extrabold uppercase tracking-wider text-secondary-foreground/80 dark:text-brand-sun">Código de retirada</div>
            <div class="text-4xl font-black tracking-[.25em] text-secondary-foreground dark:text-brand-sun" aria-label="Código de retirada">{{ a.pickup_code }}</div>
          </div>
        </div>
        <div v-if="a.status === 'AGUARDANDO'" class="border-t-2 border-border px-5 py-2.5 text-right"><button class="text-xs font-bold text-destructive hover:underline" @click="cancel(a)">Cancelar</button></div>
      </UiCard>
      <p class="text-sm text-muted-foreground">Leve seu filho à sala indicada. Na saída, apresente o código à equipe.</p>
    </section>

    <UiCard class="p-5 sm:p-6">
      <h2 class="mb-4 text-lg font-extrabold">Fazer check-in</h2>
      <CoreEmptyState v-if="!children.length" title="Cadastre seus filhos primeiro" hint="Sem filhos cadastrados não há quem enviar para a sala.">
        <UiButton class="mt-2" @click="navigateTo('/familia')">Cadastrar filho</UiButton>
      </CoreEmptyState>
      <p v-else-if="!available.length" class="text-sm text-muted-foreground">Todos os seus filhos já estão registrados neste culto. 🎉</p>
      <form v-else class="space-y-5" @submit.prevent="send">
        <div>
          <UiLabel>Código do culto (6 números)</UiLabel>
          <UiInput v-model="code" inputmode="numeric" maxlength="6" autocomplete="off" placeholder="000000" class="h-16 text-center text-3xl font-black tracking-[.4em]" required />
        </div>
        <fieldset>
          <legend class="mb-1.5 text-xs font-bold text-muted-foreground">Quem vai para a sala?</legend>
          <div class="space-y-2">
            <label v-for="c in available" :key="c.child_id" class="flex cursor-pointer items-center gap-3 rounded-xl border-2 border-input p-3 has-[:checked]:border-primary has-[:checked]:bg-accent">
              <input v-model="selected" type="checkbox" :value="c.child_id" class="h-5 w-5 accent-[hsl(var(--primary))]">
              <span class="font-extrabold">{{ c.name }}</span><span class="text-sm text-muted-foreground">{{ ageLabel(c.age_months) }}</span>
            </label>
          </div>
        </fieldset>
        <UiButton type="submit" size="lg" class="w-full" :loading="sending" :disabled="!selected.length">Estou na igreja ✋</UiButton>
      </form>
    </UiCard>
  </div>
</template>
