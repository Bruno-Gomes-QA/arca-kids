const PUBLIC = ['/login', '/cadastro', '/esqueci-senha', '/redefinir-senha', '/termos']

export default defineNuxtRouteMiddleware(async (to) => {
  const auth = useAuthStore()
  await auth.init()
  const isPublic = PUBLIC.includes(to.path)

  if (!auth.isLoggedIn) return isPublic ? undefined : navigateTo('/login')
  if (isPublic && to.path !== '/termos') return navigateTo(auth.homePath())
  if (to.path === '/') return navigateTo(auth.homePath())

  // UX apenas: o servidor é quem autoriza de verdade.
  const needed = (to.meta.permissions as string[] | undefined) ?? []
  if (needed.some((c) => !auth.can(c))) return navigateTo(auth.homePath())
})
