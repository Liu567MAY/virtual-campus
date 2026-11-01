export interface User {
  id: string
  studentId: string
  nickname: string
  major: string | null
  admissionYear: number | null
  interests: string[]
  createdAt: string
  updatedAt: string
}

export interface ApiEnvelope<T> {
  code: string
  message: string
  data: T
}

export interface CsrfData {
  headerName: string
  token: string
}

export interface RegisterRequest {
  studentId: string
  password: string
  nickname: string
  major?: string | null
  admissionYear?: number | null
  interests?: string[]
}

export interface LoginRequest {
  studentId: string
  password: string
}

export type UpdateMeRequest = Partial<Pick<User, 'nickname' | 'major' | 'admissionYear' | 'interests'>>
