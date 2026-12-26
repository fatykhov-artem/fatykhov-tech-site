<script setup lang="ts">
import { onBeforeUnmount, onMounted, useTemplateRef } from 'vue'
import type { HeroContent } from '#shared/types/home'
import { startLineAnimation } from '~/utils/lineBackground'

const props = defineProps<{
  hero: HeroContent
}>()

const canvas = useTemplateRef<HTMLCanvasElement>('heroCanvas')
let stopAnimation: (() => void) | undefined

onMounted(() => {
  if (props.hero.animated === false || !canvas.value) {
    return
  }
  stopAnimation = startLineAnimation(canvas.value)
})

onBeforeUnmount(() => {
  stopAnimation?.()
  stopAnimation = undefined
})
</script>

<template>
  <section class="ftui-hero" :aria-labelledby="hero.id" :data-node-id="hero.node ?? undefined">
    <canvas
      :id="hero.canvasId ?? undefined"
      ref="heroCanvas"
      class="ftui-hero-art"
      aria-hidden="true"
    />
    <div class="ftui-hero-veil" aria-hidden="true" />
    <div class="ftui-hero-content" :data-node-id="hero.contentNode ?? undefined">
      <a
        v-if="hero.handle"
        :id="hero.handle.id ?? undefined"
        class="ftui-handle"
        :href="hero.handle.href"
        :target="hero.handle.newTab ? '_blank' : undefined"
        :rel="hero.handle.newTab ? 'noopener noreferrer' : undefined"
      >{{ hero.handle.label }}</a>

      <h1 :id="hero.id">
        <template v-for="(line, index) in hero.heading" :key="index">
          {{ index > 0 ? ' ' : '' }}<span>{{ line }}</span>
        </template>
      </h1>

      <p class="ftui-focus">
        <template v-for="(line, index) in hero.subtitle" :key="index">
          <br v-if="index > 0">{{ line }}
        </template>
      </p>

      <div v-if="hero.socials.length || hero.action" class="ftui-hero-actions">
        <SocialLinks v-if="hero.socials.length" :links="hero.socials" />
        <a
          v-if="hero.action"
          :id="hero.action.id ?? undefined"
          class="ftui-primary"
          :href="hero.action.href"
          :target="hero.action.newTab ? '_blank' : undefined"
          :rel="hero.action.newTab ? 'noopener noreferrer' : undefined"
        >
          {{ hero.action.label }} <img src="/icons/chevron.svg" width="24" height="24" alt="">
        </a>
      </div>
    </div>
  </section>
</template>
