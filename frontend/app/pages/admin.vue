<script setup lang="ts">
import { onMounted, shallowRef } from 'vue'
import type { AdminSession, AuthSuccess } from '#shared/types/admin'
import { AdminApiError, createAdminApi } from '~/utils/adminApi'

const config = useRuntimeConfig()
const api = createAdminApi(String(config.public.apiBase || 'http://localhost:8000'))

const session = shallowRef<AdminSession | null>(null)
const checking = shallowRef(true)
const logoutBusy = shallowRef(false)

async function checkSession(): Promise<void> {
  try {
    const result = await api.getSession()
    if (result.authenticated && result.csrfToken) {
      session.value = {
        csrfToken: result.csrfToken,
        expiresIn: result.expiresIn ?? 0,
      }
    }
  } catch {
    session.value = null
  } finally {
    checking.value = false
  }
}

function handleAuthenticated(result: AuthSuccess): void {
  session.value = {
    csrfToken: result.csrfToken,
    expiresIn: result.expiresIn,
  }
}

async function handleLogout(): Promise<void> {
  if (!session.value || logoutBusy.value) {
    return
  }
  logoutBusy.value = true
  try {
    await api.logout(session.value.csrfToken)
    session.value = null
  } catch (error) {
    if (error instanceof AdminApiError && error.code === 'unauthorized') {
      session.value = null
    }
  } finally {
    logoutBusy.value = false
  }
}

function handleUnauthorized(): void {
  session.value = null
}

onMounted(() => {
  void checkSession()
})
</script>

<template>
  <div class="admin-ui">
    <AdminHeader :show-exit="Boolean(session)" @exit="handleLogout" />

    <AdminLogin
      v-if="!checking && !session"
      :request-code="api.requestCode"
      :verify-code="api.verifyCode"
      @authenticated="handleAuthenticated"
    />

    <AdminPanel
      v-else-if="session"
      :api="api"
      :csrf-token="session.csrfToken"
      @unauthorized="handleUnauthorized"
    />

    <div v-else class="admin-boot">Проверка сессии…</div>
  </div>
</template>
