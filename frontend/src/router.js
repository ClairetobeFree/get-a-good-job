import { createRouter, createWebHashHistory } from 'vue-router'
import { useAppStore } from './stores/app'

const router = createRouter({
  history: createWebHashHistory(), // file:// 下必须用 hash 模式
  routes: [
    { path: '/', redirect: '/jobs' },
    { path: '/onboarding', component: () => import('./views/Onboarding.vue'), meta: { bare: true } },
    { path: '/jobs', component: () => import('./views/Jobs.vue') },
    { path: '/life', component: () => import('./views/Life.vue') },
    { path: '/profile', component: () => import('./views/Profile.vue') },
    { path: '/settings', component: () => import('./views/Settings.vue') },
  ],
})

router.beforeEach(async (to) => {
  const store = useAppStore()
  if (!store.loaded) await store.init()
  if (!store.initialized && to.path !== '/onboarding') return '/onboarding'
  if (store.initialized && to.path === '/onboarding') return '/jobs'
})

export default router
