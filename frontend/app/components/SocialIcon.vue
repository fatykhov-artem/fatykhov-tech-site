<script setup lang="ts">
import type { SocialIconName } from '#shared/types/home'

defineProps<{
  icon: SocialIconName
}>()
</script>

<template>
  <svg
    v-if="icon === 'habr'"
    class="ftui-habr-icon"
    viewBox="-2 -2 36 36"
    aria-hidden="true"
    focusable="false"
    xmlns="http://www.w3.org/2000/svg"
  >
    <path d="M0 0v32h32V0zm9.365 5.333h2.177c1.63 0 2.188.036 2.224.151.026.089.042 1.823.042 3.865l-.01 3.708.63-.563c.88-.776 1.62-1.047 3.021-1.099.922-.026 1.297.01 1.943.24 1.417.474 2.417 1.448 2.938 2.885.203.563.229 1.151.266 5.714l.042 5.099h-4.453v-4.161c0-4.099-.01-4.151-.286-4.651-.391-.661-.813-.964-1.479-1.036-1.135-.125-1.922.26-2.37 1.188-.214.427-.24.875-.25 4.474-.016 2.198-.042 4.042-.042 4.089-.01.063-1 .099-2.203.099H9.373v-10z" />
  </svg>
  <svg
    v-else-if="icon === 'github'"
    viewBox="0 0 24 24"
    aria-hidden="true"
    focusable="false"
    xmlns="http://www.w3.org/2000/svg"
  >
    <path d="M9 19c-4.3 1.4 -4.3 -2.5 -6 -3m12 5v-3.5c0 -1 .1 -1.4 -.5 -2c2.8 -.3 5.5 -1.4 5.5 -6a4.6 4.6 0 0 0 -1.3 -3.2a4.2 4.2 0 0 0 -.1 -3.2s-1.1 -.3 -3.5 1.3a12.3 12.3 0 0 0 -6.2 0c-2.4 -1.6 -3.5 -1.3 -3.5 -1.3a4.2 4.2 0 0 0 -.1 3.2a4.6 4.6 0 0 0 -1.3 3.2c0 4.6 2.7 5.7 5.5 6c-.6 .6 -.6 1.2 -.5 2v3.5" />
  </svg>
  <svg
    v-else
    viewBox="0 0 24 24"
    aria-hidden="true"
    focusable="false"
    xmlns="http://www.w3.org/2000/svg"
  >
    <path d="M15 10l-4 4l6 6l4 -16l-18 7l4 2l2 6l3 -4" />
  </svg>
</template>
