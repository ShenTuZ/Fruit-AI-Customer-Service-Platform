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
      next('/admin/login')
    } else {
      next()
    }
  } else {
    next()
  }
})

export default router
