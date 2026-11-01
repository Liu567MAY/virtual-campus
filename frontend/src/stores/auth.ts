import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
  ApiError,
  getCurrentUser,
  invalidateCsrf,
  loginUser,
  logoutUser,
  registerUser,
  updateCurrentUser,
} from '../api/auth.ts'
import type { RegisterRequest, UpdateMeRequest, User } from '../api/types.ts'

type AuthStatus = 'unknown' | 'checking' | 'authenticated' | 'anonymous' | 'unavailable'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const status = ref<AuthStatus>('unknown')
  let restoreRequest: Promise<User | null> | null = null
  // 会话切换后忽略旧请求，防止迟到响应覆盖当前身份。
  let sessionRevision = 0

  function forgetUser(): void {
    sessionRevision++
    restoreRequest = null
    invalidateCsrf()
    user.value = null
    status.value = 'anonymous'
  }

  async function restore(force = false): Promise<User | null> {
    if (!force && status.value === 'authenticated' && user.value) return user.value
    if (!force && status.value === 'anonymous') return null
    if (restoreRequest) return restoreRequest

    const hadUser = user.value !== null
    const revision = sessionRevision
    if (!hadUser) status.value = 'checking'
    const pending = getCurrentUser()
      .then(account => {
        if (revision !== sessionRevision) return user.value
        user.value = account
        status.value = 'authenticated'
        return account
      })
      .catch((error: unknown) => {
        if (revision !== sessionRevision) return user.value
        if (error instanceof ApiError && error.code === 'UNAUTHORIZED') {
          forgetUser()
          return null
        }
        status.value = hadUser ? 'authenticated' : 'unavailable'
        throw error
      })
    restoreRequest = pending
    try {
      return await pending
    } finally {
      if (restoreRequest === pending) restoreRequest = null
    }
  }

  async function fetchMe(): Promise<User> {
    const revision = sessionRevision
    try {
      const account = await getCurrentUser()
      if (revision !== sessionRevision) {
        if (user.value) return user.value
        throw new ApiError('登录状态已变化，请重新打开个人资料。', 401, 'UNAUTHORIZED')
      }
      user.value = account
      status.value = 'authenticated'
      return account
    } catch (error) {
      if (revision !== sessionRevision) {
        if (user.value) return user.value
        throw error
      }
      if (error instanceof ApiError && error.code === 'UNAUTHORIZED') forgetUser()
      throw error
    }
  }

  function register(request: RegisterRequest): Promise<User> {
    return registerUser(request)
  }

  async function login(studentId: string, password: string): Promise<User> {
    const account = await loginUser({ studentId, password })
    sessionRevision++
    restoreRequest = null
    user.value = account
    status.value = 'authenticated'
    return account
  }

  async function logout(): Promise<void> {
    try {
      await logoutUser()
      forgetUser()
    } catch (error) {
      if (error instanceof ApiError && error.code === 'UNAUTHORIZED') {
        forgetUser()
        return
      }
      if (error instanceof ApiError && error.status === 0) {
        try {
          await fetchMe()
        } catch (verificationError) {
          if (verificationError instanceof ApiError && verificationError.code === 'UNAUTHORIZED') return
        }
      }
      throw error
    }
  }

  async function updateMe(changes: UpdateMeRequest): Promise<User> {
    const revision = sessionRevision
    try {
      const account = await updateCurrentUser(changes)
      if (revision !== sessionRevision) {
        if (user.value) return user.value
        throw new ApiError('登录状态已变化，请重新打开个人资料。', 401, 'UNAUTHORIZED')
      }
      user.value = account
      status.value = 'authenticated'
      return account
    } catch (error) {
      if (revision === sessionRevision && error instanceof ApiError && error.code === 'UNAUTHORIZED') forgetUser()
      throw error
    }
  }

  return { user, status, restore, fetchMe, register, login, logout, updateMe }
})
