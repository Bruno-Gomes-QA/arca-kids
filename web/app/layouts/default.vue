<script setup lang="ts">
import { LogOut, Menu, Moon, Sun, X } from 'lucide-vue-next'

const auth = useAuthStore()
const route = useRoute()
const { dark, toggle } = useTheme()
const drawer = ref(false)
watch(() => route.path, () => { drawer.value = false })

const roleLabel: Record<string, string> = { SUPER_ADMIN: 'Administrador', COORDENADOR: 'Coordenador', OPERADOR: 'Operador', RESPONSAVEL: 'Responsável' }
const initials = computed(() => (auth.user?.full_name ?? '?').split(' ').filter(Boolean).slice(0, 2).map((p) => p[0]).join('').toUpperCase())
</script>

<template>
  <div class="min-h-screen lg:flex">
    <!-- sidebar (desktop) + drawer (mobile) -->
    <div v-if="drawer" class="fixed inset-0 z-40 bg-foreground/40 lg:hidden" @click="drawer = false" />
    <aside :class="['fixed inset-y-0 left-0 z-50 flex w-72 flex-col border-r-2 border-sidebar-border bg-sidebar text-sidebar-foreground transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0', drawer ? 'translate-x-0' : '-translate-x-full']">
      <div class="flex items-center justify-between px-5 py-5"><CoreLogo /><button class="lg:hidden" aria-label="Fechar menu" @click="drawer = false"><X class="h-5 w-5" /></button></div>
      <nav class="flex-1 space-y-5 overflow-y-auto px-3 pb-4">
        <div v-for="g in auth.nav" :key="g.label">
          <div class="px-3 pb-1.5 text-[11px] font-extrabold uppercase tracking-wider text-muted-foreground">{{ g.label }}</div>
          <NuxtLink
            v-for="i in g.items" :key="i.key" :to="i.path"
            :class="['flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-bold transition-colors hover:bg-sidebar-accent', route.path === i.path ? 'bg-sidebar-accent text-primary' : '']"
          >
            <component :is="iconFor(i.icon)" class="h-5 w-5" />{{ i.label }}
          </NuxtLink>
        </div>
        <div v-if="!auth.nav.length" class="rounded-xl bg-muted p-4 text-sm">Sua conta ainda não tem acesso a nenhuma área. Fale com a coordenação.</div>
      </nav>
      <div class="border-t-2 border-sidebar-border p-3">
        <div class="flex items-center gap-3 rounded-xl p-2">
          <div class="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-brand-sun font-black text-secondary-foreground">{{ initials }}</div>
          <div class="min-w-0 flex-1"><div class="truncate text-sm font-extrabold">{{ auth.user?.full_name }}</div><div class="text-xs text-muted-foreground">{{ roleLabel[auth.user?.role ?? ''] }}</div></div>
        </div>
      </div>
    </aside>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="sticky top-0 z-30 flex items-center gap-3 border-b-2 border-border bg-background/85 px-4 py-3 backdrop-blur">
        <button class="rounded-xl p-2 hover:bg-muted lg:hidden" aria-label="Abrir menu" @click="drawer = true"><Menu class="h-6 w-6" /></button>
        <div class="flex-1" />
        <UiButton variant="ghost" size="icon" :aria-label="dark ? 'Tema claro' : 'Tema escuro'" @click="toggle"><component :is="dark ? Sun : Moon" class="h-5 w-5" /></UiButton>
        <UiButton variant="outline" size="sm" @click="auth.logout()"><LogOut class="h-4 w-4" />Sair</UiButton>
      </header>
      <main class="mx-auto w-full max-w-6xl flex-1 p-4 sm:p-6 lg:p-8 animate-slide-up"><slot /></main>
    </div>
  </div>
</template>
