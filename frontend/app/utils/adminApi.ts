import type { Publication } from '#shared/types/home'
import type {
  AdminPublicationPayload,
  AuthRequestResponse,
  AuthSuccess,
  PublicationType,
  PublicationTypePayload,
  SessionResponse,
  UploadedImage,
} from '#shared/types/admin'

interface ErrorDetail {
  code?: string
  message?: string
  retryAfter?: number
  attemptsLeft?: number
}

export class AdminApiError extends Error {
  code: string
  retryAfter?: number
  attemptsLeft?: number
  status?: number

  constructor(
    message: string,
    code: string,
    options: { retryAfter?: number; attemptsLeft?: number; status?: number } = {},
  ) {
    super(message)
    this.name = 'AdminApiError'
    this.code = code
    this.retryAfter = options.retryAfter
    this.attemptsLeft = options.attemptsLeft
    this.status = options.status
  }
}

function toAdminApiError(error: unknown): AdminApiError {
  const candidate = error as {
    data?: { detail?: unknown }
    statusCode?: number
    response?: { status?: number }
  }
  const status = candidate?.response?.status ?? candidate?.statusCode
  const detail = candidate?.data?.detail

  if (detail && typeof detail === 'object') {
    const data = detail as ErrorDetail
    return new AdminApiError(
      data.message || 'Не удалось выполнить запрос.',
      data.code || 'request_failed',
      {
        retryAfter: data.retryAfter,
        attemptsLeft: data.attemptsLeft,
        status,
      },
    )
  }

  if (typeof detail === 'string' && detail.trim()) {
    return new AdminApiError(detail, 'request_failed', { status })
  }

  return new AdminApiError(
    'Не удалось выполнить запрос. Проверьте соединение и попробуйте ещё раз.',
    'network_error',
    { status },
  )
}

export function createAdminApi(baseURL: string) {
  async function request<T>(
    path: string,
    options: {
      method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
      body?: Record<string, unknown> | FormData
      csrfToken?: string
    } = {},
  ): Promise<T> {
    const headers: Record<string, string> = {}
    if (options.csrfToken) {
      headers['X-CSRF-Token'] = options.csrfToken
    }

    try {
      return await $fetch<T>(path, {
        baseURL,
        method: options.method ?? 'GET',
        body: options.body,
        headers,
        credentials: 'include',
      })
    } catch (error) {
      throw toAdminApiError(error)
    }
  }

  return {
    getSession: () => request<SessionResponse>('/api/auth/session'),
    requestCode: (resend: boolean) =>
      request<AuthRequestResponse>('/api/auth/request', {
        method: 'POST',
        body: { resend },
      }),
    verifyCode: (code: string) =>
      request<AuthSuccess>('/api/auth/verify', {
        method: 'POST',
        body: { code },
      }),
    logout: (csrfToken: string) =>
      request<{ status: string }>('/api/auth/logout', {
        method: 'POST',
        csrfToken,
      }),
    listPublications: () => request<Publication[]>('/api/admin/publications'),
    createPublication: (payload: AdminPublicationPayload, csrfToken: string) =>
      request<Publication>('/api/admin/publications', {
        method: 'POST',
        body: payload,
        csrfToken,
      }),
    updatePublication: (id: number, payload: AdminPublicationPayload, csrfToken: string) =>
      request<Publication>(`/api/admin/publications/${id}`, {
        method: 'PUT',
        body: payload,
        csrfToken,
      }),
    deletePublication: (id: number, csrfToken: string) =>
      request<void>(`/api/admin/publications/${id}`, {
        method: 'DELETE',
        csrfToken,
      }),
    listPublicationTypes: () => request<PublicationType[]>('/api/admin/publication-types'),
    createPublicationType: (payload: PublicationTypePayload, csrfToken: string) =>
      request<PublicationType>('/api/admin/publication-types', {
        method: 'POST',
        body: payload,
        csrfToken,
      }),
    updatePublicationType: (id: number, payload: PublicationTypePayload, csrfToken: string) =>
      request<PublicationType>(`/api/admin/publication-types/${id}`, {
        method: 'PUT',
        body: payload,
        csrfToken,
      }),
    uploadImage: (file: File, csrfToken: string) => {
      const formData = new FormData()
      formData.append('file', file)
      return request<UploadedImage>('/api/admin/uploads/images', {
        method: 'POST',
        body: formData,
        csrfToken,
      })
    },
  }
}

export type AdminApi = ReturnType<typeof createAdminApi>
