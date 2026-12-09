<script setup lang="ts">
import { BarChart3, Download } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['REPORT_READ'] })
useHead({ title: 'Relatórios — Arca Kids+' })

interface RoomSum { room_id: number | null; room_name: string; capacity: number | null; waiting: number; present: number; picked_up: number }
interface Summary { event: { name: string }; rooms: RoomSum[]; total_waiting: number; total_present: number; total_picked_up: number }

const { api } = useApi()
const { events, selectedId, load } = useEvents()
const summary = ref<Summary | null>(null)

async function refresh() { summary.value = selectedId.value ? await api<Summary>(`/events/${selectedId.value}/summary`) : null }
onMounted(async () => { await load(); await refresh() })
watch(selectedId, refresh)

async function csv() {
  try {
    const text = await api<string>(`/events/${selectedId.value}/report.csv`, { responseType: 'text' })
    const url = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }))
    Object.assign(document.createElement('a'), { href: url, download: `culto-${selectedId.value}.csv` }).click()
    URL.revokeObjectURL(url)
  } catch (e) { toast.error(apiError(e)) }
}
</script>

<template>
  <div>
    <CorePageHeader title="Relatórios" subtitle="Somente números — nenhum dado pessoal é exportado." :icon="BarChart3">
      <UiSelect v-model="selectedId" class="min-w-56"><option v-for="e in events" :key="e.event_id" :value="e.event_id">{{ e.name }}</option></UiSelect>
      <UiButton variant="outline" :disabled="!selectedId" @click="csv"><Download class="h-4 w-4" />CSV</UiButton>
    </CorePageHeader>
    <CoreEmptyState v-if="!summary" title="Selecione um culto" :icon="BarChart3" />
    <UiCard v-else class="overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-muted text-left text-xs font-extrabold uppercase tracking-wider text-muted-foreground"><tr><th class="p-3">Sala</th><th class="p-3 text-right">Capacidade</th><th class="p-3 text-right">Aguardando</th><th class="p-3 text-right">Presentes</th><th class="p-3 text-right">Retirados</th></tr></thead>
        <tbody class="divide-y-2 divide-border">
          <tr v-for="r in summary.rooms" :key="r.room_name"><td class="p-3 font-extrabold">{{ r.room_name }}</td><td class="p-3 text-right">{{ r.capacity ?? '—' }}</td><td class="p-3 text-right">{{ r.waiting }}</td><td class="p-3 text-right">{{ r.present }}</td><td class="p-3 text-right">{{ r.picked_up }}</td></tr>
          <tr class="bg-accent/60 font-black"><td class="p-3">Total</td><td class="p-3" /><td class="p-3 text-right">{{ summary.total_waiting }}</td><td class="p-3 text-right">{{ summary.total_present }}</td><td class="p-3 text-right">{{ summary.total_picked_up }}</td></tr>
        </tbody>
      </table>
    </UiCard>
  </div>
</template>
