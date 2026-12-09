import { defineStore } from 'pinia'

export interface Me { id: number; email: string; full_name: string; role: string; permissions: string[] }
export interface NavGroup { label: string; items: { key: string; label: string; path: string; icon: string }[] }

export const useAuthStore = defineStore('auth', {
  // accessToken só em memória (nunca localStorage). A sessão é restaurada pelo cookie httpOnly de refresh.
  state: () => ({
    accessToken: null as string | null,
    user: null as Me | null,
    nav: [] as NavGroup[],
    initialized: false,
  }),
  getters: {
    isLoggedIn: (s) => !!s.accessToken && !!s.user,
    isGuardian: (s) => s.user?.role === 'RESPONSAVEL',
  },
  actions: {
    can(code: string) { return !!this.user?.permissions.includes(code) },
    homePath(): string {
      if (this.can('NAV_PANEL')) return '/painel'
      if (this.can('NAV_FAMILY')) return '/familia'
      return '/login'
    },
    async hydrate(token: string) {
      this.accessToken = token
      const h = { Authorization: `Bearer ${token}` }
      const [me, nav] = await Promise.all([
        $fetch<Me>('/api/auth/me', { headers: h }),
        $fetch<{ groups: NavGroup[] }>('/api/navigation/tree', { headers: h }),
      ])
      this.user = me
      this.nav = nav.groups
    },
    async login(email: string, password: string) {
      const r = await $fetch<{ access_token: string }>('/api/auth/login', { method: 'POST', body: { email, password } })
      await this.hydrate(r.access_token)
    },
    async register(body: Record<string, unknown>) {
      const r = await $fetch<{ access_token: string }>('/api/auth/register', { method: 'POST', body })
      await this.hydrate(r.access_token)
    },
    async refresh(): Promise<boolean> {
      try {
        const r = await $fetch<{ access_token: string }>('/api/auth/refresh', { method: 'POST' })
        await this.hydrate(r.access_token)
        return true
      } catch {
        this.clear()
        return false
      }
    },
    async init() {
      if (this.initialized) return
      await this.refresh()
      this.initialized = true
    },
    clear() { this.accessToken = null; this.user = null; this.nav = [] },
    async logout() {
      try {
        await $fetch('/api/auth/logout', { method: 'POST', headers: { Authorization: `Bearer ${this.accessToken}` } })
      } catch { /* sessão já inválida */ }
      this.clear()
      await navigateTo('/login')
    },
  },
})
