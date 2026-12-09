export function ageLabel(months: number): string {
  if (months < 24) return `${months} ${months === 1 ? 'mês' : 'meses'}`
  const y = Math.floor(months / 12)
  const m = months % 12
  return m && y < 6 ? `${y} anos e ${m} m` : `${y} anos`
}

export function timeLabel(iso?: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}

export function dateTimeLabel(iso?: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })
}

export function formatPhone(p?: string | null): string {
  if (!p) return ''
  const d = p.replace(/\D/g, '')
  if (d.length === 11) return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`
  if (d.length === 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`
  return p
}

/** Extrai mensagem PT-BR de erro do $fetch (detail string ou lista do 422). */
export function apiError(e: any): string {
  const d = e?.data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d) && d.length) return String(d[0]?.msg ?? 'Dados inválidos.').replace(/^Value error, /, '')
  if (e?.status === 429 || e?.statusCode === 429) return 'Muitas tentativas. Aguarde um pouco.'
  return 'Não foi possível concluir. Tente novamente.'
}

export const ROOM_COLORS: Record<string, { dot: string; soft: string; ring: string; label: string }> = {
  blue: { dot: 'bg-brand-blue', soft: 'bg-brand-blue/15', ring: 'ring-brand-blue/40', label: 'Azul' },
  yellow: { dot: 'bg-brand-sun', soft: 'bg-brand-sun/20', ring: 'ring-brand-sun/50', label: 'Amarelo' },
  coral: { dot: 'bg-brand-coral', soft: 'bg-brand-coral/15', ring: 'ring-brand-coral/40', label: 'Coral' },
  mint: { dot: 'bg-brand-mint', soft: 'bg-brand-mint/15', ring: 'ring-brand-mint/40', label: 'Menta' },
}
