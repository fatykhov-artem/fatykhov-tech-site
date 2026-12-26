import type { Publication } from '#shared/types/home'

export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig(event)
  return await $fetch<Publication[]>('/api/publications', { baseURL: config.apiBase })
})
