<script setup lang="ts">
import type { SocialLink } from '#shared/types/home'

withDefaults(defineProps<{
  links: SocialLink[]
  label?: string
}>(), {
  label: 'Социальные сети',
})
</script>

<template>
  <div class="ftui-social-links" role="group" :aria-label="label">
    <a
      v-for="link in links"
      :id="link.id ?? undefined"
      :key="link.icon"
      class="ftui-social-button"
      :href="link.href"
      :target="link.newTab === false ? undefined : '_blank'"
      :rel="link.newTab === false ? undefined : 'noopener noreferrer'"
      :aria-label="link.label"
    >
      <SocialIcon :icon="link.icon" />
    </a>
  </div>
</template>
