<script setup lang="ts">
import type { HomeContent, Publication } from '#shared/types/home'

const { data: home, error: homeError } = await useFetch<HomeContent>('/api/home')
const { data: publications, error: publicationsError } = await useFetch<Publication[]>('/api/publications')

if (homeError.value || !home.value || publicationsError.value || !publications.value) {
  throw createError({
    statusCode: 502,
    statusMessage: 'Home page data is unavailable',
  })
}
</script>

<template>
  <main v-if="home && publications" data-ft-ui class="ft-page">
    <HeroSection :hero="home.hero" />
    <PublicationsSection :items="publications" />
    <SiteFooter :footer="home.footer" />
  </main>
</template>
