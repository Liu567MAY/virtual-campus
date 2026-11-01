import assert from 'node:assert/strict'
import { spawn, execFileSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { createWriteStream } from 'node:fs'
import { access, mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { createServer } from 'node:net'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

// 仅创建独立临时实例，绝不连接或迁移现有 MySQL 数据库。
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const target = join(root, 'backend/virtualCampus/target')
const jar = join(target, 'virtual-campus-backend-0.0.1-SNAPSHOT.jar')
const mysqlBin = process.env.MYSQL_BIN_DIR || dirname(
  execFileSync('where.exe', ['mysql.exe'], { encoding: 'utf8', windowsHide: true }).trim().split(/\r?\n/)[0],
)
const mysqld = join(mysqlBin, 'mysqld.exe')
const mysql = join(mysqlBin, 'mysql.exe')
await Promise.all([access(jar), access(mysqld), access(mysql)])
const runDirectory = await mkdtemp(join(target, 'acceptance-'))
const dataDirectory = join(runDirectory, 'data')
await mkdir(dataDirectory)
const databasePassword = randomBytes(24).toString('hex')
const checks = []
let databaseProcess
let backendProcess
let stopping = false

function start(command, args, logName, env = process.env) {
  const log = createWriteStream(join(runDirectory, logName), { flags: 'a' })
  const child = spawn(command, args, { cwd: root, env, windowsHide: true, stdio: ['pipe', 'pipe', 'pipe'] })
  child.stdout.pipe(log, { end: false })
  child.stderr.pipe(log, { end: false })
  child.once('close', () => log.end())
  child.once('error', error => { child.spawnError = error })
  return child
}

async function finished(child, input) {
  if (input !== undefined) child.stdin.end(input)
  else child.stdin.end()
  const code = await new Promise((resolveExit, reject) => {
    child.once('error', reject)
    child.once('close', resolveExit)
  })
  if (code !== 0) throw new Error(`进程退出码 ${code}，日志目录：${runDirectory}`)
}

async function freePort() {
  const server = createServer()
  await new Promise((ready, reject) => {
    server.once('error', reject)
    server.listen(0, '127.0.0.1', ready)
  })
  const port = server.address().port
  await new Promise(done => server.close(done))
  return port
}

async function waitUntil(check, processToWatch, timeout = 60000) {
  const deadline = Date.now() + timeout
  while (Date.now() < deadline) {
    if (processToWatch.spawnError) throw processToWatch.spawnError
    if (processToWatch.exitCode !== null) throw new Error(`服务提前退出，请查看 ${runDirectory}`)
    try { if (await check()) return } catch {}
    await new Promise(done => setTimeout(done, 400))
  }
  throw new Error(`服务启动超时，请查看 ${runDirectory}`)
}

function sql(port, statement, password = databasePassword) {
  const env = { ...process.env, MYSQL_PWD: password }
  return finished(start(mysql, [
    '--no-defaults', '--protocol=TCP', '--host=127.0.0.1', `--port=${port}`,
    '--user=root', '--default-character-set=utf8mb4', '--batch', '--skip-column-names',
  ], 'mysql-client.log', env), statement)
}

function client(base) {
  let cookie = ''
  let csrf = null
  return {
    get cookie() { return cookie },
    get csrf() { return csrf },
    async request(path, { method = 'GET', body, token = csrf } = {}) {
      const headers = { Accept: 'application/json' }
      if (cookie) headers.Cookie = cookie
      if (body !== undefined) headers['Content-Type'] = 'application/json'
      if (method !== 'GET' && token) headers[token.headerName] = token.token
      const result = await fetch(base + path, {
        method, headers, body: body === undefined ? undefined : JSON.stringify(body),
        signal: AbortSignal.timeout(10000),
      })
      for (const value of result.headers.getSetCookie()) {
        if (value.startsWith('JSESSIONID=')) cookie = value.split(';')[0]
      }
      const payload = await result.json()
      return { status: result.status, ...payload }
    },
    async refreshCsrf() {
      const result = await this.request('/api/auth/csrf')
      assert.equal(result.status, 200)
      csrf = result.data
    },
  }
}

async function verify(name, run) {
  await run()
  checks.push(name)
  console.log(`PASS ${name}`)
}

async function stop(child) {
  if (!child || child.exitCode !== null) return
  const exited = new Promise(done => child.once('close', done))
  child.kill()
  await exited
}

async function cleanup() {
  if (stopping) return
  stopping = true
  await stop(backendProcess)
  await stop(databaseProcess)
}

process.once('SIGINT', () => { void cleanup() })
process.once('SIGTERM', () => { void cleanup() })

try {
  console.log('正在初始化独立 MySQL 验收实例…')
  await finished(start(mysqld, [
    '--no-defaults', '--initialize-insecure', `--basedir=${dirname(mysqlBin)}`, `--datadir=${dataDirectory}`,
  ], 'mysql-initialize.log'))
  const databasePort = await freePort()
  const backendPort = await freePort()
  databaseProcess = start(mysqld, [
    '--no-defaults', `--basedir=${dirname(mysqlBin)}`, `--datadir=${dataDirectory}`,
    '--bind-address=127.0.0.1', `--port=${databasePort}`, '--mysqlx=OFF', '--console',
    `--pid-file=${join(runDirectory, 'mysql.pid')}`,
  ], 'mysql-server.log')
  await waitUntil(async () => {
    await sql(databasePort, 'SELECT 1;', '')
    return true
  }, databaseProcess)
  const schema = await readFile(join(root, 'database/init.sql'), 'utf8')
  await sql(databasePort, `ALTER USER 'root'@'localhost' IDENTIFIED BY '${databasePassword}';\n`, '')
  await sql(databasePort, `CREATE DATABASE campus_acceptance CHARACTER SET utf8mb4;\nUSE campus_acceptance;\n${schema}`)
  const backendEnv = {
    ...process.env,
    BACKEND_PORT: String(backendPort),
    SERVER_ADDRESS: '127.0.0.1',
    SPRING_DATASOURCE_URL: `jdbc:mysql://127.0.0.1:${databasePort}/campus_acceptance?connectionTimeZone=UTC&forceConnectionTimeZoneToSession=true&characterEncoding=UTF-8`,
    SPRING_DATASOURCE_USERNAME: 'root',
    SPRING_DATASOURCE_PASSWORD: databasePassword,
  }
  const base = `http://127.0.0.1:${backendPort}`
  async function startBackend() {
    backendProcess = start('java', ['-jar', jar], 'backend.log', backendEnv)
    await waitUntil(async () => (await fetch(`${base}/api/test`, { signal: AbortSignal.timeout(2000) })).ok, backendProcess)
  }
  await startBackend()
  const first = client(base)
  const password = `Campus-${randomBytes(12).toString('hex')}`
  const account = { studentId: '2711000001', password, nickname: '验收新生', interests: ['校园漫游'] }
  await verify('匿名请求不能查看本人资料', async () => {
    assert.equal((await first.request('/api/users/me')).status, 401)
  })
  await first.refreshCsrf()
  await verify('注册写入真实数据库且不自动登录', async () => {
    const registered = await first.request('/api/auth/register', { method: 'POST', body: account })
    assert.equal(registered.status, 201)
    assert.equal(typeof registered.data.id, 'string')
    assert.equal(registered.data.passwordHash, undefined)
    assert.equal((await first.request('/api/users/me')).status, 401)
  })
  await verify('重复学号返回 409', async () => {
    assert.equal((await first.request('/api/auth/register', { method: 'POST', body: account })).status, 409)
  })
  await verify('错误密码返回 401', async () => {
    assert.equal((await first.request('/api/auth/login', {
      method: 'POST', body: { studentId: account.studentId, password: 'wrong-password' },
    })).status, 401)
  })
  const oldCookie = first.cookie
  const oldCsrf = first.csrf
  await verify('登录创建会话并轮换 Cookie', async () => {
    assert.equal((await first.request('/api/auth/login', { method: 'POST', body: accountCredentials() })).status, 200)
    assert.notEqual(first.cookie, oldCookie)
    assert.equal((await first.request('/api/users/me')).data.nickname, account.nickname)
  })
  function accountCredentials() { return { studentId: account.studentId, password } }
  await verify('登录前的 CSRF 令牌失效', async () => {
    const rejected = await first.request('/api/users/me', { method: 'PATCH', body: { nickname: '不可保存' }, token: oldCsrf })
    assert.equal(rejected.status, 403)
    assert.equal(rejected.code, 'CSRF_INVALID')
  })
  await first.refreshCsrf()
  await verify('保存资料并从数据库重新读取', async () => {
    const saved = await first.request('/api/users/me', {
      method: 'PATCH', body: { nickname: '已保存的新生', major: '计算机科学', admissionYear: 2027, interests: ['图书馆', '编程'] },
    })
    assert.equal(saved.status, 200)
    const me = await first.request('/api/users/me')
    assert.equal(me.data.nickname, '已保存的新生')
    assert.deepEqual(me.data.interests, ['图书馆', '编程'])
  })
  await verify('建筑目录与详情可查询', async () => {
    const list = await first.request('/api/buildings')
    assert.equal(list.status, 200)
    assert.equal(list.data.items.length, 26)
    assert.equal((await first.request('/api/buildings/JingYeBuilding')).data.building.name, '敬业楼')
    assert.equal((await first.request('/api/buildings/unknown')).status, 404)
  })
  await verify('反馈持久化与评分校验', async () => {
    const saved = await first.request('/api/feedback', { method: 'POST', body: { score: 4, suggestion: '真实数据库验收' } })
    assert.equal(saved.status, 201)
    assert.equal((await first.request('/api/feedback/me')).data.items[0].id, saved.data.id)
    assert.equal((await first.request('/api/feedback', { method: 'POST', body: { score: 6 } })).status, 400)
  })
  await verify('第二个用户不能读取第一个用户的反馈', async () => {
    const second = client(base)
    await second.refreshCsrf()
    const credentials = { studentId: '2711000002', password }
    assert.equal((await second.request('/api/auth/register', { method: 'POST', body: { ...credentials, nickname: '另一位新生' } })).status, 201)
    assert.equal((await second.request('/api/auth/login', { method: 'POST', body: credentials })).status, 200)
    assert.deepEqual((await second.request('/api/feedback/me')).data.items, [])
  })
  await verify('退出使服务端会话失效', async () => {
    assert.equal((await first.request('/api/auth/logout', { method: 'POST', body: {} })).status, 200)
    assert.equal((await first.request('/api/users/me')).status, 401)
  })
  await verify('服务重启后账号和资料仍然存在', async () => {
    await stop(backendProcess)
    await startBackend()
    await first.refreshCsrf()
    assert.equal((await first.request('/api/auth/login', { method: 'POST', body: accountCredentials() })).status, 200)
    assert.equal((await first.request('/api/users/me')).data.nickname, '已保存的新生')
  })
  const report = { passed: true, generatedAt: new Date().toISOString(), backendUrl: base, checks }
  await writeFile(join(runDirectory, 'result.json'), JSON.stringify(report, null, 2))
  console.log(`验收通过：${checks.length} 项；报告：${join(runDirectory, 'result.json')}`)
  if (process.argv.includes('--serve')) {
    // 仅供浏览器继续验证，按 Ctrl+C 会停止本脚本创建的两个进程。
    console.log(`BROWSER_REVIEW_READY ${base}`)
    await new Promise(done => backendProcess.once('close', done))
  }
} catch (error) {
  process.exitCode = 1
  console.error(error.message)
  console.error(`请检查日志：${runDirectory}`)
} finally {
  await cleanup()
}
