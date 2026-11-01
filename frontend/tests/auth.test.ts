import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'
import { createPinia, setActivePinia } from 'pinia'
import { invalidateCsrf } from '../src/api/auth.ts'
import { useAuthStore } from '../src/stores/auth.ts'

const originalFetch = globalThis.fetch
const user = {
  id: '1', studentId: '2712345678', nickname: '测试新生', major: null,
  admissionYear: null, interests: [], createdAt: '2026-11-01T00:00:00Z', updatedAt: '2026-11-01T00:00:00Z',
}

function response(data: unknown, status = 200, code = 'OK') {
  return new Response(JSON.stringify({ code, message: code, data }), {
    status, headers: { 'Content-Type': 'application/json' },
  })
}

function pendingResponse() {
  let resolve!: (value: Response) => void
  const promise = new Promise<Response>(done => { resolve = done })
  return { promise, resolve }
}

function setup(getMe: () => Promise<Response>, patch?: () => Promise<Response>) {
  setActivePinia(createPinia())
  invalidateCsrf()
  globalThis.fetch = async (url, init) => {
    const path = String(url)
    if (path.endsWith('/auth/csrf')) return response({ headerName: 'X-CSRF-TOKEN', token: 'test-token' })
    if (path.endsWith('/auth/logout')) return response(null)
    if (path.endsWith('/auth/login')) return response({ ...user, id: '2', nickname: '新会话' })
    if (init?.method === 'PATCH' && patch) return patch()
    return getMe()
  }
  return useAuthStore()
}

afterEach(() => {
  globalThis.fetch = originalFetch
  invalidateCsrf()
})

test('退出后迟到的身份恢复响应不能重新登录', async () => {
  const pending = pendingResponse()
  const auth = setup(() => pending.promise)
  const restoring = auth.restore()
  await auth.logout()
  pending.resolve(response(user))
  assert.equal(await restoring, null)
  assert.equal(auth.user, null)
  assert.equal(auth.status, 'anonymous')
})

test('旧恢复请求的 401 不能清除新登录的身份', async () => {
  const pending = pendingResponse()
  const auth = setup(() => pending.promise)
  const restoring = auth.restore()
  await auth.login(user.studentId, 'test-password')
  pending.resolve(response(null, 401, 'UNAUTHORIZED'))
  await restoring
  assert.equal(auth.user?.id, '2')
  assert.equal(auth.status, 'authenticated')
})

test('退出后迟到的资料查询不能返回旧用户', async () => {
  const pending = pendingResponse()
  const auth = setup(() => pending.promise)
  const querying = auth.fetchMe()
  await auth.logout()
  const rejected = assert.rejects(querying, /登录状态已变化/)
  pending.resolve(response(user))
  await rejected
  assert.equal(auth.user, null)
  assert.equal(auth.status, 'anonymous')
})

test('旧资料查询的 401 不能清除新登录的身份', async () => {
  const pending = pendingResponse()
  const auth = setup(() => pending.promise)
  const querying = auth.fetchMe()
  await auth.login(user.studentId, 'test-password')
  pending.resolve(response(null, 401, 'UNAUTHORIZED'))
  assert.equal((await querying).id, '2')
  assert.equal(auth.user?.id, '2')
  assert.equal(auth.status, 'authenticated')
})

test('迟到的资料保存响应不能撤销退出', async () => {
  const pending = pendingResponse()
  const auth = setup(async () => response(user), () => pending.promise)
  await auth.restore()
  const updating = auth.updateMe({ nickname: '已修改' })
  // 等待 PATCH 发出，再模拟用户在另一处退出。
  await new Promise(resolve => setImmediate(resolve))
  await auth.logout()
  const rejected = assert.rejects(updating, /登录状态已变化/)
  pending.resolve(response({ ...user, nickname: '已修改' }))
  await rejected
  assert.equal(auth.user, null)
  assert.equal(auth.status, 'anonymous')
})

test('身份恢复网络失败显示不可用，重试后能够恢复', async () => {
  let fail = true
  const auth = setup(async () => {
    if (fail) throw new TypeError('offline')
    return response(user)
  })
  await assert.rejects(auth.restore(), /无法连接服务器/)
  assert.equal(auth.status, 'unavailable')
  fail = false
  await auth.restore()
  assert.equal(auth.user?.id, '1')
  assert.equal(auth.status, 'authenticated')
})

test('并发恢复只发送一次本人查询', async () => {
  let count = 0
  const pending = pendingResponse()
  const auth = setup(() => { count++; return pending.promise })
  const requests = [auth.restore(), auth.restore()]
  pending.resolve(response(user))
  await Promise.all(requests)
  assert.equal(count, 1)
})
