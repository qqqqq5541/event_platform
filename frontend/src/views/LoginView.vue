<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth.js'

const auth   = useAuthStore()
const router = useRouter()
const route  = useRoute()

const email    = ref('')
const password = ref('')
const error    = ref('')
const loading  = ref(false)

async function submit() {
  error.value   = ''
  loading.value = true
  try {
    await auth.login(email.value, password.value)
    const redirect = route.query.redirect || '/'
    router.push(redirect)
  } catch (e) {
    error.value = e.response?.data?.error || 'Ошибка входа'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card card">
      <div class="auth-logo">◆ EventHub</div>
      <h2 class="mb-3">Вход в аккаунт</h2>

      <div v-if="error" class="alert alert-error mb-3">{{ error }}</div>

      <form @submit.prevent="submit">
        <div class="form-group mb-2">
          <label class="form-label">Email</label>
          <input v-model="email" type="email" class="form-input" placeholder="you@example.com" required />
        </div>
        <div class="form-group mb-3">
          <label class="form-label">Пароль</label>
          <input v-model="password" type="password" class="form-input" placeholder="••••••••" required />
        </div>
        <button class="btn btn-primary w-full btn-lg" type="submit" :disabled="loading">
          {{ loading ? 'Входим...' : 'Войти' }}
        </button>
      </form>

      <p class="auth-switch mt-3 text-center text-sm">
        Нет аккаунта?
        <RouterLink to="/register">Зарегистрироваться</RouterLink>
      </p>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: calc(100vh - var(--nav-h));
  display: flex; align-items: center; justify-content: center; padding: 2rem 1rem;
}
.auth-card { width: 100%; max-width: 420px; padding: 2.5rem; }
.auth-logo { font-size: 1.5rem; font-weight: 700; color: var(--c-primary); margin-bottom: 1.25rem; }
</style>
