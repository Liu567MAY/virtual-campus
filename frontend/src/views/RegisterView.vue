<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '../api/auth'
import type { RegisterRequest } from '../api/types'
import { safeCampusRedirect } from '../router'
import { useAuthStore } from '../stores/auth'
import './auth.css'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const studentId = ref('')
const password = ref('')
const nickname = ref('')
const major = ref('')
const admissionYear = ref('')
const interestsText = ref('')
const showPassword = ref(false)
const pending = ref(false)
const formError = ref('')
const fieldErrors = ref<Record<string, string>>({})
const redirect = safeCampusRedirect(route.query.redirect)
const optionalDetails = ref<HTMLDetailsElement>()

function parseInterests(): string[] {
  return interestsText.value.split(/[,，、\n]+/).map((item) => item.trim()).filter(Boolean)
}

function validate(): boolean {
  const errors: Record<string, string> = {}
  if (!/^27[0-9]{8}$/.test(studentId.value)) errors.studentId = '学号须为以27开头的10位数字'
  const passwordLength = Array.from(password.value).length
  if (passwordLength < 8 || passwordLength > 64 || new TextEncoder().encode(password.value).length > 72 || !password.value.trim()) {
    errors.password = '密码须为8–64个字符、UTF-8不超过72字节，且不能全为空白'
  }
  const trimmedNickname = nickname.value.trim()
  if (Array.from(trimmedNickname).length < 1 || Array.from(trimmedNickname).length > 32) errors.nickname = '昵称须为1–32个字符'
  if (Array.from(major.value.trim()).length > 100) errors.major = '专业最多100个字符'
  if (admissionYear.value && (!/^[0-9]{4}$/.test(admissionYear.value) || Number(admissionYear.value) < 1900 || Number(admissionYear.value) > 2100)) {
    errors.admissionYear = '入学年份须为1900–2100之间的整数'
  }
  const interests = parseInterests()
  if (interests.length > 10 || interests.some((item) => Array.from(item).length > 20) || new Set(interests).size !== interests.length) {
    errors.interests = '兴趣最多10项，每项1–20个字符，不能重复'
  }
  fieldErrors.value = errors
  if (errors.major || errors.admissionYear || errors.interests) optionalDetails.value!.open = true
  return Object.keys(errors).length === 0
}

async function submit() {
  formError.value = ''
  if (!validate() || pending.value) return
  const request: RegisterRequest = {
    studentId: studentId.value,
    password: password.value,
    nickname: nickname.value.trim(),
  }
  if (major.value.trim()) request.major = major.value.trim()
  if (admissionYear.value) request.admissionYear = Number(admissionYear.value)
  if (interestsText.value.trim()) request.interests = parseInterests()

  pending.value = true
  try {
    await auth.register(request)
    password.value = ''
    await router.replace({ name: 'login', query: { studentId: studentId.value, registered: '1', ...(redirect === '/' ? {} : { redirect }) } })
  } catch (error) {
    if (error instanceof ApiError) {
      fieldErrors.value = error.fieldErrors ?? {}
      formError.value = error.code === 'STUDENT_ID_EXISTS'
        ? '这个学号已经注册，可以直接登录。'
        : error.code === 'CSRF_INVALID'
          ? '注册验证已过期，请再次提交。'
          : error.code === 'SERVICE_UNAVAILABLE'
            ? '服务暂时不可用，请稍后重试。'
            : error.message || '注册失败，请稍后重试。'
      if (error.code === 'STUDENT_ID_EXISTS') fieldErrors.value.studentId = '该学号已注册'
      if (fieldErrors.value.major || fieldErrors.value.admissionYear || fieldErrors.value.interests) optionalDetails.value!.open = true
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
          <h1>新的旅程，<br>从南门开始。</h1>
          <p>创建账号后，就可以用现有角色进入校园。个人资料可在漫游时继续补充。</p>
        </div>
        <span class="auth-intro-foot">羊山湖畔 · 校园漫游</span>
      </section>

      <section class="auth-workspace" aria-labelledby="register-title">
        <div class="auth-form-shell">
          <h2 id="register-title">创建账号</h2>
          <p class="auth-lead">学号、密码和昵称为必填项。其余信息可以稍后填写。</p>
          <form class="auth-form" novalidate @submit.prevent="submit">
            <div class="auth-field">
              <label for="register-student-id">学号</label>
              <input id="register-student-id" v-model="studentId" type="text" inputmode="numeric" autocomplete="username" required placeholder="以27开头的10位数字" :aria-invalid="Boolean(fieldErrors.studentId)" :aria-describedby="fieldErrors.studentId ? 'register-student-id-error' : undefined" @input="fieldErrors.studentId = ''">
              <p v-if="fieldErrors.studentId" id="register-student-id-error" class="auth-field-error">{{ fieldErrors.studentId }}</p>
            </div>
            <div class="auth-field">
              <label for="register-password">密码</label>
              <div class="auth-password">
                <input id="register-password" v-model="password" :type="showPassword ? 'text' : 'password'" autocomplete="new-password" required placeholder="请设置密码" :aria-invalid="Boolean(fieldErrors.password)" :aria-describedby="fieldErrors.password ? 'register-password-error' : 'register-password-hint'" @input="fieldErrors.password = ''">
                <button type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" :aria-pressed="showPassword" @click="showPassword = !showPassword">{{ showPassword ? '隐藏' : '显示' }}</button>
              </div>
              <p id="register-password-hint" class="auth-field-hint">8–64个字符，UTF-8不超过72字节；无需特定符号组合。</p>
              <p v-if="fieldErrors.password" id="register-password-error" class="auth-field-error">{{ fieldErrors.password }}</p>
            </div>
            <div class="auth-field">
              <label for="register-nickname">昵称</label>
              <input id="register-nickname" v-model="nickname" type="text" autocomplete="nickname" required placeholder="希望大家怎样称呼你" :aria-invalid="Boolean(fieldErrors.nickname)" :aria-describedby="fieldErrors.nickname ? 'register-nickname-error' : undefined" @input="fieldErrors.nickname = ''">
              <p v-if="fieldErrors.nickname" id="register-nickname-error" class="auth-field-error">{{ fieldErrors.nickname }}</p>
            </div>

            <details ref="optionalDetails" class="auth-optional">
              <summary>补充更多信息（选填）</summary>
              <p class="auth-optional-copy">现在可以跳过，入校后在个人资料中补充。</p>
              <div class="auth-optional-fields">
                <div class="auth-field">
                  <label for="register-major">专业</label>
                  <input id="register-major" v-model="major" type="text" autocomplete="organization-title" placeholder="例如：计算机科学与技术" :aria-invalid="Boolean(fieldErrors.major)" :aria-describedby="fieldErrors.major ? 'register-major-error' : undefined" @input="fieldErrors.major = ''">
                  <p v-if="fieldErrors.major" id="register-major-error" class="auth-field-error">{{ fieldErrors.major }}</p>
                </div>
                <div class="auth-field">
                  <label for="register-year">入学年份</label>
                  <input id="register-year" v-model="admissionYear" type="text" inputmode="numeric" placeholder="例如：2027" :aria-invalid="Boolean(fieldErrors.admissionYear)" :aria-describedby="fieldErrors.admissionYear ? 'register-year-error' : undefined" @input="fieldErrors.admissionYear = ''">
                  <p v-if="fieldErrors.admissionYear" id="register-year-error" class="auth-field-error">{{ fieldErrors.admissionYear }}</p>
                </div>
                <div class="auth-field">
                  <label for="register-interests">兴趣</label>
                  <input id="register-interests" v-model="interestsText" type="text" placeholder="例如：摄影，篮球，阅读" :aria-invalid="Boolean(fieldErrors.interests)" :aria-describedby="fieldErrors.interests ? 'register-interests-error' : 'register-interests-hint'" @input="fieldErrors.interests = ''">
                  <p id="register-interests-hint" class="auth-field-hint">用逗号分隔，最多10项，每项最多20个字符。</p>
                  <p v-if="fieldErrors.interests" id="register-interests-error" class="auth-field-error">{{ fieldErrors.interests }}</p>
                </div>
              </div>
            </details>

            <p v-if="formError" class="auth-alert" role="alert">{{ formError }}</p>
            <button class="auth-submit" type="submit" :disabled="pending">{{ pending ? '正在创建账号…' : '创建账号' }}</button>
          </form>
          <p class="auth-switch">已有账号？ <RouterLink :to="{ name: 'login', query: redirect === '/' ? {} : { redirect } }">返回登录</RouterLink></p>
        </div>
      </section>
    </div>
  </main>
</template>
