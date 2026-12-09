/** Fetch autenticado: injeta o bearer e tenta 1 refresh em caso de 401. */
export function useApi() {
  const auth = useAuthStore()

  async function api<T>(url: string, opts: Record<string, any> = {}): Promise<T> {
    const call = () =>
      $fetch<T>(`/api${url}`, {
        ...opts,
        headers: { ...(opts.headers ?? {}), ...(auth.accessToken ? { Authorization: `Bearer ${auth.accessToken}` } : {}) },
      } as any)
    try {
      return await call()
    } catch (e: any) {
      if ((e?.status ?? e?.statusCode) === 401 && auth.accessToken) {
        if (await auth.refresh()) return await call()
        await navigateTo('/login')
      }
      throw e
    }
  }
  return { api }
}
