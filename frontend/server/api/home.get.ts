import type { HomeContent } from '#shared/types/home'

export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig(event)
  return await $fetch<HomeContent>('/api/home', { baseURL: config.apiBase })
})
