<script setup lang="ts">
import { ref, useTemplateRef } from 'vue'
import type { Publication } from '#shared/types/home'
import { AdminApiError, type AdminApi } from '~/utils/adminApi'

const props = defineProps<{
  api: AdminApi
  csrfToken: string
}>()

const emit = defineEmits<{
  deleted: [id: number]
  unauthorized: []
}>()

const dialog = useTemplateRef<HTMLDialogElement>('confirmDialog')
const target = ref<Publication | null>(null)
const errorMessage = ref('')
const deleting = ref(false)

function open(item: Publication): void {
  target.value = item
  errorMessage.value = ''
  dialog.value?.showModal()
}

function close(): void {
  dialog.value?.close()
}

async function handleConfirm(): Promise<void> {
  if (!target.value || deleting.value) {
    return
  }
  deleting.value = true
  errorMessage.value = ''
  try {
    const id = target.value.id
    await props.api.deletePublication(id, props.csrfToken)
    emit('deleted', id)
    close()
  } catch (error) {
    if (error instanceof AdminApiError) {
      if (error.code === 'unauthorized' || error.code === 'csrf_failed') {
        close()
        emit('unauthorized')
        return
      }
      errorMessage.value = error.message
    } else {
      errorMessage.value = 'Не удалось удалить публикацию'
    }
  } finally {
    deleting.value = false
  }
}

defineExpose({ open })
</script>

<template>
  <dialog ref="confirmDialog" aria-labelledby="admin-delete-title">
    <form data-part="edit" @submit.prevent="handleConfirm">
      <h2 id="admin-delete-title">Удаление публикации</h2>
      <p class="confirm-text">Вы точно хотите удалить публикацию?</p>

      <div role="alert">{{ errorMessage }}</div>

      <div class="actions">
        <button type="button" :disabled="deleting" @click="close">Отмена</button>
        <button type="submit" class="danger-button" :disabled="deleting">Удалить</button>
      </div>
    </form>
  </dialog>
</template>
