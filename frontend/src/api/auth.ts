import type { ApiEnvelope, CsrfData, LoginRequest, RegisterRequest, UpdateMeRequest, User } from './types.ts'

const API_BASE = '/api'

type JsonObject = Record<string, unknown>

function isObject(value: unknown): value is JsonObject {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function readFieldErrors(value: unknown): Record<string, string> | undefined {
  if (!isObject(value) || !isObject(value.fieldErrors)) return undefined
  const fields = Object.entries(value.fieldErrors).filter((entry): entry is [string, string] => typeof entry[1] === 'string')
  return Object.fromEntries(fields)
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly fieldErrors?: Record<string, string>,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(API_BASE + path, {
      ...init,
      credentials: 'include',
      cache: 'no-store',
      headers: {
        Accept: 'application/json',
        ...init.headers,
      },
    })
  } catch {
    throw new ApiError('无法连接服务器，请检查网络后重试。', 0, 'NETWORK_ERROR')
  }

  let payload: unknown
  try {
    payload = await response.json()
  } catch {
    throw new ApiError('服务器返回了无法识别的内容，请稍后重试。', response.status, 'INVALID_RESPONSE')
  }
  if (!isObject(payload)) {
    throw new ApiError('服务器返回了无法识别的内容，请稍后重试。', response.status, 'INVALID_RESPONSE')
  }

  const envelope = payload as unknown as ApiEnvelope<T>
  if (!response.ok || envelope.code !== 'OK') {
    const code = typeof envelope.code === 'string' ? envelope.code : 'INVALID_RESPONSE'
    const message = typeof envelope.message === 'string' && envelope.message
      ? envelope.message
      : '请求未完成，请稍后重试。'
    throw new ApiError(message, response.status, code, readFieldErrors(envelope.data))
  }
  return envelope.data
}

let csrf: CsrfData | null = null
let csrfRequest: Promise<CsrfData> | null = null
let csrfGeneration = 0

export function invalidateCsrf(): void {
  csrf = null
  csrfRequest = null
  csrfGeneration++
}

export async function ensureCsrf(): Promise<CsrfData> {
  if (csrf) return csrf
  if (csrfRequest) return csrfRequest
  const generation = csrfGeneration
  const pending = request<CsrfData>('/auth/csrf')
    .then(value => {
      if (!value || typeof value.headerName !== 'string' || typeof value.token !== 'string') {
        throw new ApiError('无法获取请求验证信息，请重试。', 200, 'INVALID_RESPONSE')
      }
      if (generation === csrfGeneration) csrf = value
      return value
    })
  csrfRequest = pending
  try {
    return await pending
  } finally {
    if (csrfRequest === pending) csrfRequest = null
  }
}

async function write<T>(path: string, method: 'POST' | 'PATCH', body: JsonObject): Promise<T> {
  const verification = await ensureCsrf()
  try {
    return await request<T>(path, {
      method,
      headers: {
        'Content-Type': 'application/json',
        [verification.headerName]: verification.token,
      },
      body: JSON.stringify(body),
    })
  } catch (error) {
    if (error instanceof ApiError && error.code === 'CSRF_INVALID') {
      invalidateCsrf()
      void ensureCsrf().catch(() => undefined)
    }
    throw error
  }
}

export function registerUser(body: RegisterRequest): Promise<User> {
  return write<User>('/auth/register', 'POST', body as unknown as JsonObject)
}

export async function loginUser(body: LoginRequest): Promise<User> {
  const user = await write<User>('/auth/login', 'POST', body as unknown as JsonObject)
  invalidateCsrf()
  return user
}

export async function logoutUser(): Promise<void> {
  await write<null>('/auth/logout', 'POST', {})
  invalidateCsrf()
}

export function getCurrentUser(): Promise<User> {
  return request<User>('/users/me')
}

export function updateCurrentUser(body: UpdateMeRequest): Promise<User> {
  return write<User>('/users/me', 'PATCH', body as JsonObject)
}
