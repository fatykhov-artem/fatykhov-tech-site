<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'
import type { Publication } from '#shared/types/home'
import type { PublicationType } from '#shared/types/admin'
import { AdminApiError, type AdminApi } from '~/utils/adminApi'

const props = defineProps<{
  api: AdminApi
  csrfToken: string
}>()

const emit = defineEmits<{
  unauthorized: []
}>()

const publications = ref<Publication[]>([])
const types = ref<PublicationType[]>([])
const loading = ref(true)
const loadError = ref('')
const notice = ref('')
const query = ref('')
const filterTypeId = ref('')

const heading = useTemplateRef<HTMLHeadingElement>('heading')
const editor = useTemplateRef<{ open: (item?: Publication | null) => void }>('editor')
const confirmDialog = useTemplateRef<{ open: (item: Publication) => void }>('confirmDialog')

const filteredPublications = computed(() => {
  const search = query.value.trim().toLowerCase()
  return publications.value.filter((publication) => {
    const matchesType = !filterTypeId.value || String(publication.typeId) === filterTypeId.value
    const matchesTitle = !search || publication.title.toLowerCase().includes(search)
    return matchesType && matchesTitle
  })
})

function resetFilters(): void {
  query.value = ''
  filterTypeId.value = ''
}

function handleError(error: unknown): void {
  if (error instanceof AdminApiError && (error.code === 'unauthorized' || error.code === 'csrf_failed')) {
    emit('unauthorized')
    return
  }
  loadError.value = error instanceof AdminApiError
    ? error.message
    : 'Не удалось загрузить данные административной панели.'
}

async function loadData(): Promise<void> {
  loading.value = true
  loadError.value = ''
  try {
    const [publicationList, typeList] = await Promise.all([
      props.api.listPublications(),
      props.api.listPublicationTypes(),
    ])
    publications.value = publicationList
    types.value = typeList
  } catch (error) {
    handleError(error)
  } finally {
    loading.value = false
  }
}

function openCreate(): void {
  editor.value?.open()
}

function openEdit(item: Publication): void {
  editor.value?.open(item)
}

function openDelete(item: Publication): void {
  confirmDialog.value?.open(item)
}

async function handleSaved(_publication: Publication, created: boolean): Promise<void> {
  await loadData()
  resetFilters()
  notice.value = created ? 'Пост добавлен' : 'Изменения сохранены'
}

function handleDeleted(id: number): void {
  publications.value = publications.value.filter(item => item.id !== id)
  notice.value = 'Публикация удалена'
}

function handleTypeSaved(type: PublicationType, editing: boolean): void {
  if (editing) {
    const index = types.value.findIndex(item => item.id === type.id)
    if (index >= 0) {
      types.value.splice(index, 1, type)
    } else {
      types.value.push(type)
    }
    publications.value = publications.value.map(publication =>
      publication.typeId === type.id
        ? { ...publication, type: type.name, typeColor: type.color }
        : publication,
    )
  } else {
    types.value.push(type)
  }
  resetFilters()
  notice.value = 'Тип сохранён'
}

function clearNotice(): void {
  notice.value = ''
}

onMounted(() => {
  void loadData().then(() => {
    void nextTick(() => heading.value?.focus())
  })
})
</script>

<template>
  <main>
    <div class="bar">
      <h1 ref="heading" tabindex="-1">Публикации</h1>
      <button type="button" class="gold" data-part="add" @click="openCreate">
        Добавить пост
      </button>
    </div>

    <div class="filters">
      <input
        v-model="query"
        data-part="query"
        type="search"
        placeholder="Поиск по заголовку"
        aria-label="Поиск по заголовку"
        @input="clearNotice"
      >
      <select
        v-model="filterTypeId"
        data-part="filter"
        aria-label="Тип публикации"
        @change="clearNotice"
      >
        <option value="">Все типы</option>
        <option v-for="type in types" :key="type.id" :value="String(type.id)">
          {{ type.name }}
        </option>
      </select>
    </div>

    <div data-part="notice" role="status">{{ notice }}</div>

    <table>
      <thead>
        <tr>
          <th>Название</th>
          <th>Тип</th>
          <th>Площадка</th>
          <th>Действие</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in filteredPublications" :key="item.id">
          <td>
            <div class="name">
              <div class="thumb" :style="{ borderColor: item.typeColor }">
                <img v-if="item.imageUrl" :src="item.imageUrl" alt="" referrerpolicy="no-referrer">
              </div>
              <strong>{{ item.title }}</strong>
            </div>
          </td>
          <td :style="{ color: item.typeColor }">{{ item.type }}</td>
          <td>{{ item.platform }}</td>
          <td>
            <div class="row-actions">
              <button
                type="button"
                :aria-label="`Изменить: ${item.title}`"
                @click="openEdit(item)"
              >
                Изменить
              </button>
              <button
                type="button"
                class="icon-delete"
                :aria-label="`Удалить: ${item.title}`"
                title="Удалить публикацию"
                @click="openDelete(item)"
              />
            </div>
          </td>
        </tr>
      </tbody>
    </table>

    <div v-if="!loading && !loadError && !filteredPublications.length" data-part="empty">
      <p>Публикаций не найдено</p>
      <button type="button" @click="resetFilters">Сбросить фильтры</button>
    </div>

    <p v-if="loading" data-part="notice" role="status">Загрузка публикаций…</p>
    <div v-if="loadError" role="alert">{{ loadError }}</div>

    <AdminPublicationEditor
      ref="editor"
      :api="api"
      :csrf-token="csrfToken"
      :types="types"
      @saved="handleSaved"
      @type-saved="handleTypeSaved"
      @unauthorized="emit('unauthorized')"
    />

    <AdminConfirmDialog
      ref="confirmDialog"
      :api="api"
      :csrf-token="csrfToken"
      @deleted="handleDeleted"
      @unauthorized="emit('unauthorized')"
    />
  </main>
</template>
