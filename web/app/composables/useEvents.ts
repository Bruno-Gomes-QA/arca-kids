export interface ServiceEvent { event_id: number; name: string; starts_at: string; status: string; checkin_code: string; closed_at: string | null }

/** Lista de cultos + seleção (padrão: o primeiro aberto, senão o mais recente). */
export function useEvents() {
  const { api } = useApi()
  const events = ref<ServiceEvent[]>([])
  const selectedId = useState<number | null>('selected-event', () => null)

  async function load() {
    events.value = await api<ServiceEvent[]>('/events')
    const stillThere = events.value.some((e) => e.event_id === selectedId.value)
    if (!stillThere) selectedId.value = (events.value.find((e) => e.status === 'ABERTO') ?? events.value[0])?.event_id ?? null
  }
  const selected = computed(() => events.value.find((e) => e.event_id === selectedId.value) ?? null)
  return { events, selectedId, selected, load }
}
