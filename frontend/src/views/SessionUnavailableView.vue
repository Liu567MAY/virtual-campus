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
const pending = ref(false)
const errorMessage = ref('')

function originalDestination(raw: unknown): string {
  if (typeof raw !== 'string' || !raw.startsWith('/') || raw.startsWith('//') || raw.includes('\\') || /[\u0000-\u001f]/.test(raw)) return '/'
  try {
    const resolved = router.resolve(raw)
    return ['campus', 'login', 'register'].includes(String(resolved.name)) ? resolved.fullPath : '/'
  } catch {
    return '/'
  }
}

const destination = originalDestination(route.query.redirect)

async function retry() {
  if (pending.value) return
  pending.value = true
  errorMessage.value = ''
  try {
    const user = await auth.restore(true)
    if (user || destination.startsWith('/login') || destination.startsWith('/register')) {
      await router.replace(destination)
    } else {
      const redirect = safeCampusRedirect(destination)
      await router.replace({ name: 'login', query: redirect === '/' ? {} : { redirect } })
    }
  } catch (error) {
    errorMessage.value = error instanceof ApiError && error.code === 'SERVICE_UNAVAILABLE'
      ? '服务暂时不可用，请稍后重试。'
      : '仍无法确认登录状态，请检查网络后重试。'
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
          <h1>校园还在这里，<br>稍等片刻。</h1>
          <p>我们正在确认你的登录状态。确认后会带你回到原来的校园视图。</p>
        </div>
        <span class="auth-intro-foot">羊山湖畔 · 校园漫游</span>
      </section>

      <section class="auth-workspace" aria-labelledby="session-title">
        <div class="auth-form-shell">
          <h2 id="session-title">暂时无法进入校园</h2>
          <p class="auth-lead">登录状态尚未确认。请检查网络连接，然后重试。</p>
          <p v-if="errorMessage" class="auth-alert" role="alert">{{ errorMessage }}</p>
          <button type="button" class="auth-submit" :disabled="pending" @click="retry">{{ pending ? '正在确认…' : '重新确认登录状态' }}</button>
        </div>
      </section>
    </div>
  </main>
</template>
