<script setup lang="ts">
import type { Publication } from '#shared/types/home'

defineProps<{
  items: Publication[]
}>()
</script>

<template>
  <section id="publications" class="ftui-publications" aria-labelledby="publications-title">
    <div class="ftui-section-head" data-node-id="11:144">
      <h2 id="publications-title">Публикации</h2>
    </div>
    <div id="cards" class="ftui-cards" data-node-id="11:261">
      <PublicationCard
        v-for="item in items"
        :key="item.id"
        :item="item"
      />
    </div>
  </section>
</template>
