<script setup lang="ts">
import type { FooterContent } from '#shared/types/home'

defineProps<{
  footer: FooterContent
}>()
</script>

<template>
  <footer class="ftui-footer" :data-node-id="footer.node ?? undefined">
    <span>{{ footer.label }}</span>
    <div class="ftui-footer-links">
      <a
        v-for="link in footer.links"
        :id="link.id ?? undefined"
        :key="link.href"
        :href="link.href"
        :target="link.newTab ? '_blank' : undefined"
        :rel="link.newTab ? 'noopener noreferrer' : undefined"
      >{{ `${link.label}\u00a0 ↗` }}</a>
    </div>
  </footer>
</template>
