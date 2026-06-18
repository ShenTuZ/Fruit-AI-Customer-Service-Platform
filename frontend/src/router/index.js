import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  {
    path: '/',
    name: 'CustomerChat',
    component: () => import('../views/CustomerChat.vue'),
  },
  {
    path: '/admin/login',
    name: 'AdminLogin',
    component: () => import('../views/AdminLogin.vue'),
  },
  {
    path: '/admin',
    name: 'AdminLayout',
    component: () => import('../views/AdminLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'AdminDashboard',
        component: () => import('../views/AdminDashboard.vue'),
      },
      {
        path: 'knowledge',
        name: 'KnowledgeManage',
        component: () => import('../views/KnowledgeManage.vue'),
      },
      {
        path: 'chat-logs',
        name: 'ChatHistory',
        component: () => import('../views/ChatHistory.vue'),
      },
      {
        path: 'settings',
        name: 'SystemSettings',
        component: () => import('../views/SystemSettings.vue'),
      },
      {
        path: 'rag',
        name: 'RagSettings',
        component: () => import('../views/RagSettings.vue'),
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫
router.beforeEach((to, from, next) => {
  if (to.meta.requiresAuth) {
    const userStore = useUserStore()
    if (!userStore.token) {
      return next('/admin/login')
    }
    // 检查 JWT 是否过期
    try {
      const payload = JSON.parse(atob(userStore.token.split('.')[1]))
      if (payload.exp && payload.exp * 1000 < Date.now()) {
        userStore.logout()
        return next('/admin/login')
      }
    } catch {
      // token 格式异常，视为无效
      userStore.logout()
      return next('/admin/login')
    }
    next()
  } else {
    next()
  }
})

export default router
