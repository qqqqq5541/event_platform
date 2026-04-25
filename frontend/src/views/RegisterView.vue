<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth.js'

const auth   = useAuthStore()
const router = useRouter()

const name     = ref('')
const email    = ref('')
const password = ref('')
const role     = ref('participant')
const error    = ref('')
const loading  = ref(false)

async function submit() {
  error.value   = ''
  loading.value = true
  try {
    await auth.register(email.value, password.value, name.value, role.value)
    router.push('/')
  } catch (e) {
    const details = e.response?.data?.details
    if (details) {
      error.value = Object.values(details).flat().join(', ')
    } else {
      error.value = e.response?.data?.error || 'Ошибка регистрации'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card card">
      <div class="auth-logo">◆ EventHub</div>
      <h2 class="mb-3">Регистрация</h2>

      <div v-if="error" class="alert alert-error mb-3">{{ error }}</div>

      <form @submit.prevent="submit">
        <div class="form-group mb-2">
          <label class="form-label">Имя</label>
          <input v-model="name" type="text" class="form-input" placeholder="Иван Иванов" required />
        </div>
        <div class="form-group mb-2">
          <label class="form-label">Email</label>
          <input v-model="email" type="email" class="form-input" placeholder="you@example.com" required />
        </div>
        <div class="form-group mb-2">
          <label class="form-label">Пароль</label>
          <input v-model="password" type="password" class="form-input" placeholder="Минимум 6 символов" required minlength="6" />
        </div>
        <div class="form-group mb-3">
          <label class="form-label">Я хочу</label>
          <div class="role-toggle">
            <button
              type="button" class="role-btn" :class="{ active: role === 'participant' }"
              @click="role = 'participant'"
            >👤 Посещать мероприятия</button>
            <button
              type="button" class="role-btn" :class="{ active: role === 'organizer' }"
              @click="role = 'organizer'"
            >🎯 Организовывать</button>
          </div>
        </div>
        <button class="btn btn-primary w-full btn-lg" type="submit" :disabled="loading">
          {{ loading ? 'Регистрация...' : 'Создать аккаунт' }}
        </button>
      </form>

      <p class="mt-3 text-center text-sm">
        Уже есть аккаунт? <RouterLink to="/login">Войти</RouterLink>
      </p>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: calc(100vh - var(--nav-h));
  display: flex; align-items: center; justify-content: center; padding: 2rem 1rem;
}
.auth-card  { width: 100%; max-width: 440px; padding: 2.5rem; }
.auth-logo  { font-size: 1.5rem; font-weight: 700; color: var(--c-primary); margin-bottom: 1.25rem; }

.role-toggle { display: grid; grid-template-columns: 1fr 1fr; gap: .75rem; }
.role-btn {
  padding: .9rem; border-radius: var(--radius-sm); border: 1.5px solid var(--c-border);
  background: var(--c-surface); cursor: pointer; font-size: .9rem; transition: all .18s;
  color: var(--c-text-2);
}
.role-btn:hover  { border-color: var(--c-primary); color: var(--c-primary); }
.role-btn.active { border-color: var(--c-primary); background: rgba(108,71,255,.06); color: var(--c-primary); font-weight: 600; }
</style>
