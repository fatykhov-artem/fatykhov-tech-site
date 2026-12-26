<script setup lang="ts">
import type { HomeContent, Publication } from '#shared/types/home'

const SITE_URL = 'https://fatykhov.tech/'
const OG_TITLE = 'Fatykhov Tech · Артём Фатыхов'
const OG_DESCRIPTION = 'Делюсь опытом управления командами разработки, пишу о технологиях, искусственном интеллекте и собственных проектах.'
const OG_IMAGE_ALT = 'Fatykhov Tech - персональный сайт Артёма Фатыхова о разработке, управлении командами и искусственном интеллекте'
const OG_IMAGE_PRIMARY = 'https://fatykhov.tech/og.image.png'
const OG_IMAGE_SQUARE = 'https://fatykhov.tech/og-square.png'

useSeoMeta({
  title: 'Fatykhov Tech | Артём Фатыхов',
  description: 'Персональный сайт Артёма Фатыхова. Разработка программного обеспечения, управление инженерными командами и искусственный интеллект. Авторские статьи, проекты и практический опыт.',
  ogTitle: OG_TITLE,
  ogDescription: OG_DESCRIPTION,
  ogSiteName: 'Fatykhov Tech',
  ogUrl: SITE_URL,
  ogType: 'website',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
  twitterTitle: OG_TITLE,
  twitterDescription: OG_DESCRIPTION,
  twitterImage: OG_IMAGE_PRIMARY,
  twitterImageAlt: OG_IMAGE_ALT,
})

useHead({
  link: [
    { key: 'canonical', rel: 'canonical', href: SITE_URL },
  ],
  meta: [
    { key: 'og:image:primary', property: 'og:image', content: OG_IMAGE_PRIMARY },
    { key: 'og:image:primary:type', property: 'og:image:type', content: 'image/png' },
    { key: 'og:image:primary:width', property: 'og:image:width', content: '1200' },
    { key: 'og:image:primary:height', property: 'og:image:height', content: '630' },
    { key: 'og:image:primary:alt', property: 'og:image:alt', content: OG_IMAGE_ALT },
    { key: 'og:image:square', property: 'og:image', content: OG_IMAGE_SQUARE },
    { key: 'og:image:square:type', property: 'og:image:type', content: 'image/png' },
    { key: 'og:image:square:width', property: 'og:image:width', content: '1080' },
    { key: 'og:image:square:height', property: 'og:image:height', content: '1080' },
    { key: 'og:image:square:alt', property: 'og:image:alt', content: OG_IMAGE_ALT },
  ],
})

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
