<script setup lang="ts">
import { Pencil, Plus, Users } from 'lucide-vue-next'
import { toast } from 'vue-sonner'

definePageMeta({ permissions: ['USER_READ'] })
useHead({ title: 'Equipe — Arca Kids+' })

interface Staff { user_id: number; full_name: string; email: string; role_code: string; status: string; last_login_at: string | null }
interface RoleOpt { code: string; name: string }
const auth = useAuthStore()
const { api } = useApi()
const staff = ref<Staff[]>([])
const roles = ref<RoleOpt[]>([])
const open = ref(false)
const editing = ref<Staff | null>(null)
const saving = ref(false)
const form = reactive({ full_name: '', email: '', password: '', role_code: 'OPERADOR', status: 'ATIVO' })

async function load() {
  ;[staff.value, roles.value] = await Promise.all([api<Staff[]>('/staff'), api<RoleOpt[]>('/roles')])
}
onMounted(load)

const roleName = (c: string) => ({ SUPER_ADMIN: 'Administrador', COORDENADOR: 'Coordenador', OPERADOR: 'Operador' } as Record<string, string>)[c] ?? c
const canEdit = (s: Staff) => auth.can('USER_MANAGE') && roles.value.some((r) => r.code === s.role_code)

function openNew() { editing.value = null; Object.assign(form, { full_name: '', email: '', password: '', role_code: roles.value[0]?.code ?? 'OPERADOR', status: 'ATIVO' }); open.value = true }
function openEdit(s: Staff) { editing.value = s; Object.assign(form, { full_name: s.full_name, email: s.email, password: '', role_code: s.role_code, status: s.status }); open.value = true }

async function save() {
  saving.value = true
  try {
    if (editing.value) {
      await api(`/staff/${editing.value.user_id}`, { method: 'PATCH', body: { full_name: form.full_name, role_code: form.role_code, status: form.status, new_password: form.password || null } })
    } else {
      await api('/staff', { method: 'POST', body: { full_name: form.full_name, email: form.email, password: form.password, role_code: form.role_code } })
    }
    open.value = false
    toast.success('Salvo!')
    await load()
  } catch (e) { toast.error(apiError(e)) } finally { saving.value = false }
}
</script>

<template>
  <div>
    <CorePageHeader title="Equipe" subtitle="Pessoas da igreja com acesso ao sistema." :icon="Users">
      <UiButton v-if="auth.can('USER_MANAGE')" @click="openNew"><Plus class="h-4 w-4" />Novo usuário</UiButton>
    </CorePageHeader>
    <div class="grid gap-3">
      <UiCard v-for="s in staff" :key="s.user_id" class="flex flex-wrap items-center justify-between gap-3 p-4">
        <div><div class="font-extrabold">{{ s.full_name }}</div><div class="text-sm text-muted-foreground">{{ s.email }} · último acesso {{ dateTimeLabel(s.last_login_at) }}</div></div>
        <div class="flex items-center gap-2">
          <UiBadge tone="info">{{ roleName(s.role_code) }}</UiBadge>
          <UiBadge :tone="s.status === 'ATIVO' ? 'success' : 'neutral'">{{ s.status === 'ATIVO' ? 'Ativo' : 'Inativo' }}</UiBadge>
          <UiButton v-if="canEdit(s)" variant="ghost" size="icon" :aria-label="`Editar ${s.full_name}`" @click="openEdit(s)"><Pencil class="h-4 w-4" /></UiButton>
        </div>
      </UiCard>
    </div>
    <UiDialog v-model="open" :title="editing ? 'Editar usuário' : 'Novo usuário'">
      <form id="st-form" class="space-y-4" @submit.prevent="save">
        <div><UiLabel>Nome completo</UiLabel><UiInput v-model="form.full_name" required minlength="3" /></div>
        <div><UiLabel>E-mail</UiLabel><UiInput v-model="form.email" type="email" required :disabled="!!editing" /></div>
        <div><UiLabel>{{ editing ? 'Nova senha (deixe vazio para manter)' : 'Senha inicial (mín. 8)' }}</UiLabel><CorePasswordInput v-model="form.password" :required="!editing" minlength="8" autocomplete="new-password" /></div>
        <div><UiLabel>Papel</UiLabel><UiSelect v-model="form.role_code"><option v-for="r in roles" :key="r.code" :value="r.code">{{ r.name }}</option></UiSelect></div>
        <div v-if="editing"><UiLabel>Situação</UiLabel><UiSelect v-model="form.status"><option value="ATIVO">Ativo</option><option value="INATIVO">Inativo</option></UiSelect></div>
      </form>
      <template #footer><UiButton variant="outline" @click="open = false">Cancelar</UiButton><UiButton type="submit" form="st-form" :loading="saving">Salvar</UiButton></template>
    </UiDialog>
  </div>
</template>
