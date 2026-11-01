<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '../api/auth'
import { safeCampusRedirect } from '../router'
import { useAuthStore } from '../stores/auth'
import './auth.css'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const studentIdFromRoute = typeof route.query.studentId === 'string' ? route.query.studentId : ''
const studentId = ref(/^27[0-9]{8}$/.test(studentIdFromRoute) ? studentIdFromRoute : '')
const password = ref('')
const showPassword = ref(false)
const pending = ref(false)
const formError = ref('')
const fieldErrors = ref<Record<string, string>>({})
const redirect = safeCampusRedirect(route.query.redirect)
const registeredNotice = ref(route.query.registered === '1')

function validate(): boolean {
  const errors: Record<string, string> = {}
  if (!/^27[0-9]{8}$/.test(studentId.value)) errors.studentId = '学号须为以27开头的10位数字'
  if (!password.value) errors.password = '请输入密码'
  fieldErrors.value = errors
  return Object.keys(errors).length === 0
}

async function submit() {
  registeredNotice.value = false
  formError.value = ''
  if (!validate() || pending.value) return
  pending.value = true
  try {
    await auth.login(studentId.value, password.value)
    password.value = ''
    await router.replace(redirect)
  } catch (error) {
    if (error instanceof ApiError) {
      fieldErrors.value = error.fieldErrors ?? {}
      formError.value = error.code === 'INVALID_CREDENTIALS'
        ? '学号或密码错误，请检查后重试。'
        : error.code === 'CSRF_INVALID'
          ? '登录验证已过期，请再次提交。'
          : error.code === 'SERVICE_UNAVAILABLE'
            ? '服务暂时不可用，请稍后重试。'
            : error.message || '登录失败，请稍后重试。'
    } else {
      formError.value = '连接失败，请检查网络后重试。'
    }
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <main class="auth-page">
    <div class="auth-layout">
      <section class="auth-intro" aria-label="校园漫游介绍">
        <span class="auth-brand">仙林 · 虚拟校园</span>
        <div class="auth-intro-copy">
          <h1>从这里，<br>走进校园。</h1>
          <p>登录后从南门出发，用自己的脚步认识校园的道路与建筑。</p>
        </div>
        <span class="auth-intro-foot">羊山湖畔 · 校园漫游</span>
      </section>

      <section class="auth-workspace" aria-labelledby="login-title">
        <div class="auth-form-shell">
          <h2 id="login-title">欢迎回来</h2>
          <p class="auth-lead">使用学号和密码登录，继续你的校园探索。</p>
          <form class="auth-form" novalidate @submit.prevent="submit">
            <div class="auth-field">
              <label for="login-student-id">学号</label>
              <input id="login-student-id" v-model="studentId" type="text" inputmode="numeric" autocomplete="username" required placeholder="以27开头的10位数字" :aria-invalid="Boolean(fieldErrors.studentId)" :aria-describedby="fieldErrors.studentId ? 'login-student-id-error' : undefined" @input="fieldErrors.studentId = ''; formError = ''">
              <p v-if="fieldErrors.studentId" id="login-student-id-error" class="auth-field-error">{{ fieldErrors.studentId }}</p>
            </div>
            <div class="auth-field">
              <label for="login-password">密码</label>
              <div class="auth-password">
                <input id="login-password" v-model="password" :type="showPassword ? 'text' : 'password'" autocomplete="current-password" required placeholder="请输入密码" :aria-invalid="Boolean(fieldErrors.password)" :aria-describedby="fieldErrors.password ? 'login-password-error' : undefined" @input="fieldErrors.password = ''; formError = ''">
                <button type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" :aria-pressed="showPassword" @click="showPassword = !showPassword">{{ showPassword ? '隐藏' : '显示' }}</button>
              </div>
              <p v-if="fieldErrors.password" id="login-password-error" class="auth-field-error">{{ fieldErrors.password }}</p>
            </div>
            <p v-if="registeredNotice" class="auth-alert auth-success" role="status">账号已创建，请使用学号和密码登录。</p>
            <p v-if="formError" class="auth-alert" role="alert">{{ formError }}</p>
            <button class="auth-submit" type="submit" :disabled="pending">{{ pending ? '正在登录…' : '进入校园' }}</button>
          </form>
          <p class="auth-switch">还没有账号？ <RouterLink :to="{ name: 'register', query: redirect === '/' ? {} : { redirect } }">注册账号</RouterLink></p>
        </div>
      </section>
    </div>
  </main>
</template>
