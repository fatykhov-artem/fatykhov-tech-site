export interface AuthRequestResponse {
  status: 'sent' | 'active'
  expiresIn: number
  retryAfter: number
}

export interface SessionResponse {
  authenticated: boolean
  csrfToken: string | null
  expiresIn: number | null
}

export interface AuthSuccess {
  status: 'ok'
  csrfToken: string
  expiresIn: number
}

export interface AdminSession {
  csrfToken: string
  expiresIn: number
}

export interface PublicationType {
  id: number
  name: string
  color: string
}

export type PublicationTypePayload = {
  name: string
  color: string
}

export type AdminPublicationPayload = {
  imageUrl: string
  preheaderText: string | null
  typeId: number
  platform: string
  title: string
  linkText: string
  url: string
}

export type UploadedImage = {
  url: string
  filename: string
}
