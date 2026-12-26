<script setup lang="ts">
withDefaults(defineProps<{
  brand?: string
  accent?: string
  area?: string
  showExit?: boolean
}>(), {
  brand: 'Fatykhov',
  accent: ' Tech',
  area: 'Admin',
  showExit: false,
})

defineEmits<{
  exit: []
}>()
</script>

<template>
  <header>
    <strong>{{ brand }}<span>{{ accent }}</span> <b>/</b> <em>{{ area }}</em></strong>
    <button
      v-if="showExit"
      type="button"
      data-part="leave"
      @click="$emit('exit')"
    >
      Выйти
    </button>
  </header>
</template>
