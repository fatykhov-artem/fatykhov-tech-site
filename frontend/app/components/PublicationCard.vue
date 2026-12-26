<script setup lang="ts">
import { computed } from 'vue'
import type { Publication } from '#shared/types/home'

const props = defineProps<{
  item: Publication
}>()

const cardStyle = computed<Record<string, string>>(() => ({
  '--ftui-accent': props.item.accentColor,
  '--ftui-preheader-color': props.item.preheaderColor,
}))
</script>

<template>
  <a
    :id="`card-${item.id}`"
    class="ftui-card"
    :href="item.url"
    target="_blank"
    rel="noopener noreferrer"
    :style="cardStyle"
  >
    <div
      class="ftui-card-cover"
      :class="{ 'ftui-has-image': item.imageUrl }"
      aria-hidden="true"
    >
      <div class="ftui-placeholder" />
      <img
        v-if="item.imageUrl"
        class="ftui-card-image"
        :src="item.imageUrl"
        alt=""
        loading="lazy"
      >
      <div class="ftui-cover-accent" />
      <span v-if="item.preheaderText" class="ftui-cover-host">{{ item.preheaderText }}</span>
    </div>
    <div class="ftui-card-body">
      <div class="ftui-meta">
        <span class="ftui-category">{{ item.type }}</span>
        <span aria-hidden="true">·</span>
        <span class="ftui-platform">{{ item.platform }}</span>
      </div>
      <h3>{{ item.title }}</h3>
      <span class="ftui-read">
        <span class="ftui-read-label">{{ item.linkText }}</span>
        <img src="/icons/external.svg" width="21" height="21" alt="">
      </span>
    </div>
  </a>
</template>
