<script setup lang="ts">
import { useRoute } from 'vue-router'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()
const route = useRoute()
</script>

<template>
  <main v-if="(auth.status === 'unknown' || auth.status === 'checking') && route.name !== 'session-unavailable'" class="session-check" role="status" aria-live="polite">
    <div class="session-check-inner">
      <span class="session-check-mark" aria-hidden="true">◌</span>
      <h1>正在确认登录状态</h1>
      <p>马上带你进入校园。</p>
    </div>
  </main>
  <RouterView v-else />
</template>

<style>
* { box-sizing: border-box; }
html, body, #app { width: 100%; height: 100%; min-height: 100%; margin: 0; }
body { color: #32493d; background: #dce8e7; font-family: "Microsoft YaHei", "PingFang SC", system-ui, sans-serif; }
.session-check { min-height: 100dvh; display: grid; place-items: center; padding: 24px; background: #dce8e7; }
.session-check-inner { width: min(360px, 100%); padding: 30px; border-radius: 16px; background: #fffdf3; text-align: center; box-shadow: 0 16px 48px #2647341b; }
.session-check-mark { display: block; color: #739177; font-size: 36px; }
.session-check h1 { margin: 9px 0; color: #32493d; font-size: 20px; font-weight: 600; }
.session-check p { margin: 0; color: #617264; font-size: 13px; }
</style>
