import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api/index.js'

export const useAuthStore = defineStore('auth', () => {
  const user  = ref(JSON.parse(localStorage.getItem('user') || 'null'))
  const token = ref(localStorage.getItem('token') || '')

  const isLoggedIn    = computed(() => !!token.value)
  const isAdmin       = computed(() => user.value?.role === 'admin')
  const isOrganizer   = computed(() => user.value?.role === 'organizer')
  const isParticipant = computed(() => user.value?.role === 'participant')

  function _persist(t, u) {
    token.value = t
    user.value  = u
    localStorage.setItem('token', t)
    localStorage.setItem('user', JSON.stringify(u))
  }

  function _clear() {
    token.value = ''
    user.value  = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  async function register(email, password, name, role = 'participant') {
    const { data } = await api.post('/auth/register', { email, password, name, role })
    _persist(data.token, data.user)
    return data.user
  }

  async function login(email, password) {
    const { data } = await api.post('/auth/login', { email, password })
    _persist(data.token, data.user)
    return data.user
  }

  async function logout() {
    try { await api.post('/auth/logout') } catch {}
    _clear()
  }

  // Восстанавливаем сессию при перезагрузке страницы
  async function fetchMe() {
    if (!token.value) return null
    try {
      const { data } = await api.get('/auth/me')
      user.value = data.user
      localStorage.setItem('user', JSON.stringify(data.user))
      return data.user
    } catch {
      _clear()
      return null
    }
  }

  return { user, token, isLoggedIn, isAdmin, isOrganizer, isParticipant,
           register, login, logout, fetchMe }
})
