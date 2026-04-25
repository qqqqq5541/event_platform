import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth.js'

const routes = [
  { path: '/',          name: 'home',        component: () => import('@/views/HomeView.vue') },
  { path: '/login',     name: 'login',       component: () => import('@/views/LoginView.vue') },
  { path: '/register',  name: 'register',    component: () => import('@/views/RegisterView.vue') },
  { path: '/events/:id',name: 'event',       component: () => import('@/views/EventView.vue') },
  {
    path: '/profile',
    name: 'profile',
    component: () => import('@/views/ProfileView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/dashboard',
    name: 'dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { requiresAuth: true, roles: ['organizer', 'admin'] },
  },
  {
    path: '/events/create',
    name: 'create-event',
    component: () => import('@/views/CreateEventView.vue'),
    meta: { requiresAuth: true, roles: ['organizer', 'admin'] },
  },
  {
    path: '/events/:id/edit',
    name: 'edit-event',
    component: () => import('@/views/CreateEventView.vue'),
    meta: { requiresAuth: true, roles: ['organizer', 'admin'] },
  },
  {
    path: '/admin',
    name: 'admin',
    component: () => import('@/views/AdminView.vue'),
    meta: { requiresAuth: true, roles: ['admin'] },
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

// Navigation guard: проверка авторизации и ролей
router.beforeEach((to, _from, next) => {
  const auth = useAuthStore()

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return next({ name: 'login', query: { redirect: to.fullPath } })
  }

  if (to.meta.roles && !to.meta.roles.includes(auth.user?.role)) {
    return next({ name: 'home' })
  }

  // Уже авторизованным незачем заходить на /login и /register
  if ((to.name === 'login' || to.name === 'register') && auth.isLoggedIn) {
    return next({ name: 'home' })
  }

  next()
})

export default router
