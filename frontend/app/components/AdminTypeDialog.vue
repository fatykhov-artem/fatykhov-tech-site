<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import type { PublicationType } from '#shared/types/admin'
import { AdminApiError, type AdminApi } from '~/utils/adminApi'
import { toColorInput } from '~/utils/colors'

const props = defineProps<{
  api: AdminApi
  csrfToken: string
  types: PublicationType[]
}>()

const emit = defineEmits<{
  saved: [type: PublicationType, editing: boolean]
  unauthorized: []
}>()

const dialog = useTemplateRef<HTMLDialogElement>('typeDialog')
const nameInput = useTemplateRef<HTMLInputElement>('nameInput')
const editingType = ref<PublicationType | null>(null)
const name = ref('')
const color = ref('#ffd66a')
const errorMessage = ref('')
const saving = ref(false)

const editing = computed(() => editingType.value !== null)
const title = computed(() => editing.value ? 'Цвет типа' : 'Новый тип')

function open(type?: PublicationType | null): void {
  editingType.value = type ?? null
  name.value = type?.name ?? ''
  color.value = toColorInput(type?.color, '#ffd66a')
  errorMessage.value = ''
  dialog.value?.showModal()
  if (!type) {
    void nextTick(() => nameInput.value?.focus())
  }
}

function close(): void {
  dialog.value?.close()
}

async function handleSubmit(): Promise<void> {
  if (saving.value) {
    return
  }
  const trimmedName = name.value.trim()
  if (!trimmedName) {
    errorMessage.value = 'Введите название'
    return
  }
  if (
    !editing.value
    && props.types.some(type => type.name.trim().toLowerCase() === trimmedName.toLowerCase())
  ) {
    errorMessage.value = 'Тип с таким названием уже существует'
    return
  }

  saving.value = true
  errorMessage.value = ''
  try {
    const payload = { name: trimmedName, color: color.value }
    const result = editingType.value
      ? await props.api.updatePublicationType(editingType.value.id, payload, props.csrfToken)
      : await props.api.createPublicationType(payload, props.csrfToken)
    emit('saved', result, editing.value)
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
      errorMessage.value = 'Не удалось сохранить тип'
    }
  } finally {
    saving.value = false
  }
}

defineExpose({ open })
</script>

<template>
  <dialog ref="typeDialog" data-part="types" aria-labelledby="admin-type-title">
    <form data-part="typeForm" @submit.prevent="handleSubmit">
      <h2 id="admin-type-title">{{ title }}</h2>

      <label>
        Название типа
        <input
          ref="nameInput"
          v-model="name"
          name="typeName"
          maxlength="45"
          required
          :readonly="editing"
        >
      </label>

      <label>
        Цвет акцента
        <input v-model="color" name="color" type="color">
      </label>

      <div role="alert">{{ errorMessage }}</div>

      <div class="actions">
        <button type="button" :disabled="saving" @click="close">Отмена</button>
        <button type="submit" class="gold" :disabled="saving">Сохранить</button>
      </div>
    </form>
  </dialog>
</template>
