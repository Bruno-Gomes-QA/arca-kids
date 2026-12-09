<script setup lang="ts">
import { ScrollText } from 'lucide-vue-next'

definePageMeta({ permissions: ['AUDIT_READ'] })
useHead({ title: 'Auditoria — Arca Kids+' })

interface Row { audit_id: number; user_id: number | null; action: string; entity: string | null; entity_id: number | null; created_at: string }
const { api } = useApi()
const rows = ref<Row[]>([])
onMounted(async () => { rows.value = await api<Row[]>('/audit') })

const tone = (a: string) => (a.includes('DELETE') || a.includes('DENIED') ? 'danger' : a.includes('CREATE') || a.includes('OPEN') || a === 'REGISTER' ? 'success' : a.includes('UPDATE') || a.includes('CHANGE') ? 'warning' : 'neutral') as 'danger' | 'success' | 'warning' | 'neutral'
</script>

<template>
  <div>
    <CorePageHeader title="Auditoria" subtitle="Quem fez o quê. Nenhum dado pessoal é registrado aqui." :icon="ScrollText" />
    <UiCard class="overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-muted text-left text-xs font-extrabold uppercase tracking-wider text-muted-foreground"><tr><th class="p-3">Quando</th><th class="p-3">Ação</th><th class="p-3">Alvo</th><th class="p-3">Usuário (id)</th></tr></thead>
        <tbody class="divide-y-2 divide-border">
          <tr v-for="r in rows" :key="r.audit_id"><td class="whitespace-nowrap p-3">{{ dateTimeLabel(r.created_at) }}</td><td class="p-3"><UiBadge :tone="tone(r.action)">{{ r.action }}</UiBadge></td><td class="p-3">{{ r.entity }} {{ r.entity_id }}</td><td class="p-3">{{ r.user_id ?? '—' }}</td></tr>
        </tbody>
      </table>
    </UiCard>
  </div>
</template>
