// Proxy same-origin para a API (mantém o cookie de refresh httpOnly sem CORS).
export default defineEventHandler((event) => {
  const target = useRuntimeConfig(event).apiUrl
  return proxyRequest(event, `${target}${event.path}`)
})
