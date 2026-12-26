<script setup lang="ts">
import { computed, nextTick, reactive, ref, shallowRef, useTemplateRef, watch } from 'vue'
import type { Publication } from '#shared/types/home'
import type { AdminPublicationPayload, PublicationType } from '#shared/types/admin'
import { AdminApiError, type AdminApi } from '~/utils/adminApi'
import { toColorInput } from '~/utils/colors'

const props = defineProps<{
  api: AdminApi
  csrfToken: string
  types: PublicationType[]
}>()

const emit = defineEmits<{
  saved: [publication: Publication, created: boolean]
  typeSaved: [type: PublicationType, editing: boolean]
  unauthorized: []
}>()

const editorDialog = useTemplateRef<HTMLDialogElement>('editorDialog')
const titleInput = useTemplateRef<HTMLInputElement>('titleInput')
const fileInput = useTemplateRef<HTMLInputElement>('fileInput')
const typeDialog = useTemplateRef<{ open: (type?: PublicationType | null) => void }>('typeDialog')

const editingId = shallowRef<number | null>(null)
const catalog = ref<PublicationType[]>([])
const selectedTypeId = ref('')
const previousTypeId = ref('')
const errorMessage = ref('')
const previewError = ref(false)
const saving = ref(false)
const uploading = ref(false)

const form = reactive({
  title: '',
  platform: '',
  linkText: '',
  url: '',
  imageUrl: '',
  preheaderText: '',
})

const currentType = computed(() =>
  catalog.value.find(type => String(type.id) === selectedTypeId.value) ?? null,
)
const currentColorInput = computed(() => toColorInput(currentType.value?.color, '#ffd66a'))
const colorButtonStyle = computed<Record<string, string>>(() => ({
  '--selected': currentColorInput.value,
}))
const colorButtonLabel = computed(() => `${currentColorInput.value.toUpperCase()} · Изменить`)

watch(() => form.imageUrl, () => {
  previewError.value = false
})

function open(item?: Publication | null): void {
  editingId.value = item?.id ?? null
  catalog.value = props.types.map(type => ({ ...type }))
  selectedTypeId.value = item
    ? String(item.typeId)
    : (catalog.value[0] ? String(catalog.value[0].id) : '')
  previousTypeId.value = selectedTypeId.value
  errorMessage.value = ''
  previewError.value = false
  uploading.value = false

  form.title = item?.title ?? ''
  form.platform = item?.platform ?? ''
  form.linkText = item?.linkText ?? ''
  form.url = item?.url ?? ''
  form.imageUrl = item?.imageUrl ?? ''
  form.preheaderText = item?.preheaderText ?? ''

  editorDialog.value?.showModal()
  editorDialog.value?.scrollTo(0, 0)
  void nextTick(() => titleInput.value?.focus())
}

function close(): void {
  editorDialog.value?.close()
}

function openTypeDialog(type: PublicationType | null = null): void {
  typeDialog.value?.open(type)
}

function handleTypeSelect(event: Event): void {
  const select = event.target as HTMLSelectElement
  const value = select.value

  if (value === '__edit__') {
    selectedTypeId.value = previousTypeId.value
    select.value = previousTypeId.value
    openTypeDialog(currentType.value)
    return
  }
  if (!value) {
    selectedTypeId.value = previousTypeId.value
    select.value = previousTypeId.value
    openTypeDialog(null)
    return
  }

  selectedTypeId.value = value
  previousTypeId.value = value
}

function openTypeEditor(): void {
  openTypeDialog(currentType.value)
}

function handleTypeSaved(type: PublicationType, editing: boolean): void {
  if (editing) {
    const index = catalog.value.findIndex(item => item.id === type.id)
    if (index >= 0) {
      catalog.value.splice(index, 1, type)
    } else {
      catalog.value.push(type)
    }
  } else {
    catalog.value.push(type)
  }
  emit('typeSaved', type, editing)
  selectedTypeId.value = String(type.id)
  previousTypeId.value = String(type.id)
}

function handleTypeUnauthorized(): void {
  close()
  emit('unauthorized')
}

function triggerUpload(): void {
  if (!uploading.value && !saving.value) {
    fileInput.value?.click()
  }
}

function handleError(error: unknown): void {
  if (error instanceof AdminApiError) {
    if (error.code === 'unauthorized' || error.code === 'csrf_failed') {
      close()
      emit('unauthorized')
      return
    }
    errorMessage.value = error.message
    return
  }
  errorMessage.value = 'Не удалось выполнить запрос. Попробуйте ещё раз.'
}

async function handleFileSelected(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) {
    return
  }
  if (uploading.value || saving.value) {
    input.value = ''
    return
  }

  uploading.value = true
  errorMessage.value = ''
  try {
    const uploaded = await props.api.uploadImage(file, props.csrfToken)
    form.imageUrl = uploaded.url
    previewError.value = false
  } catch (error) {
    handleError(error)
  } finally {
    uploading.value = false
    input.value = ''
  }
}

function buildPayload(): AdminPublicationPayload | null {
  if (!selectedTypeId.value) {
    errorMessage.value = 'Выберите тип публикации'
    return null
  }
  return {
    imageUrl: form.imageUrl.trim(),
    preheaderText: form.preheaderText.trim() || null,
    typeId: Number(selectedTypeId.value),
    platform: form.platform.trim(),
    title: form.title.trim(),
    linkText: form.linkText.trim(),
    url: form.url.trim(),
  }
}

async function handleSave(): Promise<void> {
  if (saving.value || uploading.value) {
    return
  }
  const payload = buildPayload()
  if (!payload) {
    return
  }

  saving.value = true
  errorMessage.value = ''
  try {
    if (editingId.value !== null) {
      const updated = await props.api.updatePublication(editingId.value, payload, props.csrfToken)
      emit('saved', updated, false)
    } else {
      const created = await props.api.createPublication(payload, props.csrfToken)
      emit('saved', created, true)
    }
    close()
  } catch (error) {
    handleError(error)
  } finally {
    saving.value = false
  }
}

defineExpose({ open })
</script>

<template>
  <dialog ref="editorDialog" aria-labelledby="admin-editor-title">
    <form data-part="edit" @submit.prevent="handleSave">
      <h2 id="admin-editor-title">
        {{ editingId !== null ? 'Редактирование поста' : 'Новый пост' }}
      </h2>

      <label>
        Заголовок
        <input
          ref="titleInput"
          v-model="form.title"
          name="title"
          required
          maxlength="300"
        >
      </label>

      <div class="pair">
        <label>
          Тип публикации
          <select
            name="typeId"
            :value="selectedTypeId"
            @change="handleTypeSelect"
          >
            <option
              v-for="type in catalog"
              :key="type.id"
              :value="String(type.id)"
            >
              {{ type.name }}
            </option>
            <option v-if="currentType" value="__edit__">
              Изменить тип «{{ currentType.name }}»
            </option>
            <option value="">Добавить новый тип</option>
          </select>
        </label>
        <label>
          Площадка
          <input
            v-model="form.platform"
            name="platform"
            required
            maxlength="45"
          >
        </label>
      </div>

      <label>
        Ссылка на публикацию
        <input
          v-model="form.url"
          name="url"
          required
          type="url"
          pattern="https?://.+"
          placeholder="https://"
        >
      </label>

      <label>
        Текст ссылки
        <input
          v-model="form.linkText"
          name="linkText"
          required
          maxlength="70"
          placeholder="Читать статью"
        >
      </label>

      <label>
        Обложка по ссылке
        <input
          v-model="form.imageUrl"
          name="imageUrl"
          maxlength="2048"
          placeholder="/images/... или https://"
        >
      </label>

      <div class="upload-row">
        <button
          type="button"
          class="upload-button"
          :disabled="uploading || saving"
          @click="triggerUpload"
        >
          {{ uploading ? 'Загрузка…' : 'Загрузить картинку' }}
        </button>
        <input
          ref="fileInput"
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          hidden
          @change="handleFileSelected"
        >
      </div>

      <div v-if="form.imageUrl" class="cover-preview">
        <img
          :src="form.imageUrl"
          alt="Предпросмотр обложки"
          @load="previewError = false"
          @error="previewError = true"
        >
        <span v-if="previewError" class="preview-error">Не удалось загрузить изображение</span>
      </div>

      <div class="pair">
        <label>
          Текст предзаголовка
          <input
            v-model="form.preheaderText"
            name="preheaderText"
            maxlength="65"
            placeholder="Можно оставить пустым"
          >
        </label>
        <div class="colorbox">
          Цвет типа
          <button
            type="button"
            data-part="recolor"
            :style="colorButtonStyle"
            :disabled="!currentType || saving"
            @click="openTypeEditor"
          >
            {{ colorButtonLabel }}
          </button>
        </div>
      </div>

      <div role="alert">{{ errorMessage }}</div>

      <div class="actions">
        <button type="button" :disabled="saving || uploading" @click="close">
          Отмена
        </button>
        <button type="submit" class="gold" :disabled="saving || uploading">
          {{ saving ? 'Сохраняем…' : 'Сохранить' }}
        </button>
      </div>
    </form>

    <AdminTypeDialog
      ref="typeDialog"
      :api="api"
      :csrf-token="csrfToken"
      :types="catalog"
      @saved="handleTypeSaved"
      @unauthorized="handleTypeUnauthorized"
    />
  </dialog>
</template>
