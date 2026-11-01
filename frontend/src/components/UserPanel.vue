<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '../api/auth'
import type { UpdateMeRequest, User } from '../api/types'
import { useAuthStore } from '../stores/auth'

const emit = defineEmits<{ close: [] }>()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const dialog = ref<HTMLDialogElement>()
const closeButton = ref<HTMLButtonElement>()
const profile = ref<User | null>(null)
const loading = ref(true)
const saving = ref(false)
const loadError = ref('')
const saveError = ref('')
const success = ref('')
const fieldErrors = ref<Record<string, string>>({})
const nickname = ref('')
const major = ref('')
const admissionYear = ref('')
const interestsText = ref('')
const originalInterestsText = ref('')
let disposed = false

function applyProfile(user: User) {
  profile.value = user
  nickname.value = user.nickname
  major.value = user.major ?? ''
  admissionYear.value = user.admissionYear === null ? '' : String(user.admissionYear)
  interestsText.value = user.interests.join('，')
  originalInterestsText.value = interestsText.value
}

function parseInterests(): string[] {
  return interestsText.value.split(/[,，、\n]+/).map((item) => item.trim()).filter(Boolean)
}

function currentInterests(): string[] {
  return interestsText.value === originalInterestsText.value && profile.value ? profile.value.interests : parseInterests()
}

function handleError(error: unknown, fallback: string): string {
  if (!(error instanceof ApiError)) return fallback
  if (error.code === 'UNAUTHORIZED') {
    void router.replace({ name: 'login', query: { redirect: route.fullPath } })
    return '登录已过期，请重新登录。'
  }
  if (error.code === 'CSRF_INVALID') return '保存验证已过期，请再次提交。'
  if (error.code === 'SERVICE_UNAVAILABLE') return '服务暂时不可用，请稍后重试。'
  return error.message || fallback
}

async function loadProfile() {
  loading.value = true
  loadError.value = ''
  try {
    const user = await auth.fetchMe()
    if (!disposed) applyProfile(user)
  } catch (error) {
    if (!disposed) loadError.value = handleError(error, '资料暂时无法加载，请重试。')
  } finally {
    if (!disposed) loading.value = false
  }
}

function validate(): boolean {
  const errors: Record<string, string> = {}
  const trimmedNickname = nickname.value.trim()
  if (Array.from(trimmedNickname).length < 1 || Array.from(trimmedNickname).length > 32) errors.nickname = '昵称须为1–32个字符'
  if (Array.from(major.value.trim()).length > 100) errors.major = '专业最多100个字符'
  if (admissionYear.value && (!/^[0-9]{4}$/.test(admissionYear.value) || Number(admissionYear.value) < 1900 || Number(admissionYear.value) > 2100)) errors.admissionYear = '入学年份须为1900–2100之间的整数'
  const interests = currentInterests()
  if (interests.length > 10 || interests.some((item) => Array.from(item).length > 20) || new Set(interests).size !== interests.length) errors.interests = '兴趣最多10项，每项1–20个字符，不能重复'
  fieldErrors.value = errors
  return Object.keys(errors).length === 0
}

async function save() {
  if (!profile.value || saving.value) return
  saveError.value = ''
  success.value = ''
  if (!validate()) return
  const user = profile.value
  const patch: UpdateMeRequest = {}
  const nextNickname = nickname.value.trim()
  const nextMajor = major.value.trim() || null
  const nextYear = admissionYear.value ? Number(admissionYear.value) : null
  const nextInterests = currentInterests()
  if (nextNickname !== user.nickname) patch.nickname = nextNickname
  if (nextMajor !== user.major) patch.major = nextMajor
  if (nextYear !== user.admissionYear) patch.admissionYear = nextYear
  if (nextInterests.length !== user.interests.length || nextInterests.some((item, index) => item !== user.interests[index])) patch.interests = nextInterests
  if (Object.keys(patch).length === 0) {
    success.value = '资料没有变化。'
    return
  }
  saving.value = true
  try {
    const updated = await auth.updateMe(patch)
    if (!disposed) {
      applyProfile(updated)
      success.value = '资料已保存。'
    }
  } catch (error) {
    if (!disposed) {
      fieldErrors.value = error instanceof ApiError ? error.fieldErrors ?? {} : {}
      saveError.value = handleError(error, '资料保存失败，请稍后重试。')
    }
  } finally {
    if (!disposed) saving.value = false
  }
}

function close() { if (!saving.value) emit('close') }
function onCancel(event: Event) { event.preventDefault(); close() }
function displayDate(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium' }).format(date)
}

onMounted(() => {
  dialog.value?.showModal()
  closeButton.value?.focus()
  void loadProfile()
})
onBeforeUnmount(() => { disposed = true; if (dialog.value?.open) dialog.value.close() })
</script>

<template>
  <dialog ref="dialog" class="user-dialog" aria-labelledby="user-dialog-title" @cancel="onCancel">
    <div class="user-dialog-header">
      <div><h2 id="user-dialog-title">个人资料</h2><p>完善自己的信息，回到原地继续漫游。</p></div>
      <button ref="closeButton" type="button" class="user-dialog-close" :disabled="saving" aria-label="关闭个人资料" @click="close">关闭</button>
    </div>
    <div v-if="loading" class="user-dialog-state" role="status">正在读取你的资料…</div>
    <div v-else-if="loadError" class="user-dialog-state">
      <p class="user-dialog-error" role="alert">{{ loadError }}</p>
      <button type="button" class="user-dialog-secondary" @click="loadProfile">重新加载</button>
    </div>
    <form v-else-if="profile" class="user-dialog-form" novalidate @submit.prevent="save">
      <div class="user-dialog-readonly">
        <div><span>学号</span><strong>{{ profile.studentId }}</strong></div>
        <div><span>加入时间</span><strong>{{ displayDate(profile.createdAt) }}</strong></div>
      </div>
      <div class="user-dialog-field">
        <label for="profile-nickname">昵称</label>
        <input id="profile-nickname" v-model="nickname" type="text" autocomplete="nickname" :aria-invalid="Boolean(fieldErrors.nickname)" :aria-describedby="fieldErrors.nickname ? 'profile-nickname-error' : undefined" @input="fieldErrors.nickname = ''">
        <p v-if="fieldErrors.nickname" id="profile-nickname-error" class="user-dialog-error">{{ fieldErrors.nickname }}</p>
      </div>
      <div class="user-dialog-field">
        <label for="profile-major">专业 <span>选填</span></label>
        <input id="profile-major" v-model="major" type="text" placeholder="尚未填写" :aria-invalid="Boolean(fieldErrors.major)" :aria-describedby="fieldErrors.major ? 'profile-major-error' : undefined" @input="fieldErrors.major = ''">
        <p v-if="fieldErrors.major" id="profile-major-error" class="user-dialog-error">{{ fieldErrors.major }}</p>
      </div>
      <div class="user-dialog-field">
        <label for="profile-year">入学年份 <span>选填</span></label>
        <input id="profile-year" v-model="admissionYear" type="text" inputmode="numeric" placeholder="例如：2027" :aria-invalid="Boolean(fieldErrors.admissionYear)" :aria-describedby="fieldErrors.admissionYear ? 'profile-year-error' : undefined" @input="fieldErrors.admissionYear = ''">
        <p v-if="fieldErrors.admissionYear" id="profile-year-error" class="user-dialog-error">{{ fieldErrors.admissionYear }}</p>
      </div>
      <div class="user-dialog-field">
        <label for="profile-interests">兴趣 <span>选填</span></label>
        <input id="profile-interests" v-model="interestsText" type="text" placeholder="摄影，篮球，阅读" :aria-invalid="Boolean(fieldErrors.interests)" :aria-describedby="fieldErrors.interests ? 'profile-interests-error' : 'profile-interests-hint'" @input="fieldErrors.interests = ''">
        <p id="profile-interests-hint" class="user-dialog-hint">用逗号分隔，最多10项，每项最多20个字符。清空输入即可清除兴趣。</p>
        <p v-if="fieldErrors.interests" id="profile-interests-error" class="user-dialog-error">{{ fieldErrors.interests }}</p>
      </div>
      <p v-if="saveError" class="user-dialog-alert" role="alert">{{ saveError }}</p>
      <p v-if="success" class="user-dialog-success" role="status">{{ success }}</p>
      <div class="user-dialog-actions">
        <button type="button" class="user-dialog-secondary" :disabled="saving" @click="close">取消</button>
        <button type="submit" class="user-dialog-primary" :disabled="saving">{{ saving ? '正在保存…' : '保存资料' }}</button>
      </div>
    </form>
  </dialog>
</template>

<style scoped>
.user-dialog { width: min(520px, calc(100vw - 28px)); max-height: calc(100dvh - 28px); margin: auto; padding: 0; overflow: auto; border: 0; border-radius: 16px; background: #fffdf5; color: #304638; box-shadow: 0 18px 60px #18332638; font-family: "Microsoft YaHei", "PingFang SC", system-ui, sans-serif; scrollbar-color: #a6b6a0 #fffdf5; }
.user-dialog::backdrop { background: #1c342a99; }
.user-dialog-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; padding: 26px 28px 22px; border-bottom: 1px solid #e0e6d9; }
.user-dialog h2 { margin: 0 0 7px; font-size: 24px; font-weight: 600; letter-spacing: -.02em; }
.user-dialog-header p { margin: 0; color: #617264; font-size: 12px; line-height: 1.6; }
.user-dialog-close { padding: 7px 9px; border: 0; border-radius: 7px; background: transparent; color: #456450; font: inherit; font-size: 12px; white-space: nowrap; }
.user-dialog-close:hover { background: #edf1e9; }
.user-dialog-state { padding: 32px 28px; color: #617264; font-size: 13px; line-height: 1.7; }
.user-dialog-form { display: grid; gap: 17px; padding: 23px 28px 28px; }
.user-dialog-readonly { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; padding: 15px; border-radius: 10px; background: #eef3eb; }
.user-dialog-readonly div { display: grid; gap: 5px; }
.user-dialog-readonly span { color: #637568; font-size: 11px; }
.user-dialog-readonly strong { color: #304638; font-size: 13px; font-weight: 600; font-variant-numeric: tabular-nums; }
.user-dialog-field { display: grid; gap: 7px; }
.user-dialog-field label { color: #3b5744; font-size: 13px; font-weight: 600; }
.user-dialog-field label span { margin-left: 4px; color: #6f8072; font-size: 11px; font-weight: 400; }
.user-dialog-field input { width: 100%; min-height: 43px; padding: 9px 12px; border: 1px solid #d6dfd0; border-radius: 9px; background: #fff; color: #304638; font: inherit; font-size: 13px; caret-color: #456e56; }
.user-dialog-field input::placeholder { color: #718375; opacity: 1; }
.user-dialog-field input[aria-invalid="true"] { border-color: #ac5946; }
.user-dialog-field input:focus-visible, .user-dialog :is(button):focus-visible { outline: 2px solid #8cae8b; outline-offset: 2px; }
.user-dialog-hint { margin: 0; color: #617264; font-size: 11px; line-height: 1.5; }
.user-dialog-error { margin: 0; color: #9a4739; font-size: 12px; line-height: 1.5; }
.user-dialog-alert, .user-dialog-success { margin: 0; padding: 10px 12px; border-radius: 8px; font-size: 12px; line-height: 1.6; }
.user-dialog-alert { background: #f8e9e3; color: #853e31; }
.user-dialog-success { background: #e6f1e5; color: #2e6746; }
.user-dialog-actions { display: flex; justify-content: flex-end; gap: 10px; padding-top: 7px; }
.user-dialog-actions button, .user-dialog-state button { min-height: 40px; padding: 9px 16px; border-radius: 8px; font: inherit; font-size: 12px; }
.user-dialog-secondary { border: 1px solid #cbd8c9; background: #fffdf5; color: #456450; }
.user-dialog-secondary:hover:not(:disabled) { background: #f0f3eb; }
.user-dialog-primary { border: 1px solid #456e56; background: #456e56; color: #fffdf5; }
.user-dialog-primary:hover:not(:disabled) { background: #315641; }
.user-dialog button:disabled { opacity: .62; cursor: wait; }
.user-dialog ::selection { color: #183629; background: #bed6bb; }
@media (max-width: 520px) { .user-dialog-header { padding: 22px 20px 19px; } .user-dialog-form { padding: 20px; } .user-dialog-readonly { grid-template-columns: 1fr; } }
</style>
