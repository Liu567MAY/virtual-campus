import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'campus',
      component: () => import('../views/CampusView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/LoginView.vue'),
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('../views/RegisterView.vue'),
    },
    {
      path: '/session-unavailable',
      name: 'session-unavailable',
      component: () => import('../views/SessionUnavailableView.vue'),
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

export function safeCampusRedirect(raw: unknown): string {
  if (typeof raw !== 'string' || !raw.startsWith('/') || raw.startsWith('//') || raw.includes('\\')) return '/'
  if (/[\u0000-\u001f]/.test(raw)) return '/'
  try {
    const resolved = router.resolve(raw)
    return resolved.name === 'campus' ? resolved.fullPath : '/'
  } catch {
    return '/'
  }
}

router.beforeEach(async to => {
  if (to.name === 'session-unavailable') return true

  const auth = useAuthStore()
  try {
    await auth.restore()
  } catch {
    return { name: 'session-unavailable', query: { redirect: to.fullPath } }
  }

  if (to.meta.requiresAuth && !auth.user) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if ((to.name === 'login' || to.name === 'register') && auth.user) {
    return safeCampusRedirect(to.query.redirect)
  }
  return true
})

export default router
