<script setup>
import { ref } from 'vue'
import api from '@/api/index.js'
import { useAuthStore } from '@/stores/auth.js'
import { useRouter } from 'vue-router'

const props  = defineProps({ event: { type: Object, required: true } })
const emit   = defineEmits(['close', 'bought'])

const auth   = useAuthStore()
const router = useRouter()

const ticketType = ref('free')
const loading    = ref(false)
const error      = ref('')
const success    = ref(false)
const ticket     = ref(null)

async function buy() {
  if (!auth.isLoggedIn) {
    router.push({ name: 'login', query: { redirect: `/events/${props.event.id}` } })
    return
  }
  loading.value = true
  error.value   = ''
  try {
    const { data } = await api.post('/tickets/buy', {
      event_id:    props.event.id,
      ticket_type: ticketType.value,
    })
    ticket.value  = data.ticket
    success.value = true
    emit('bought', data.ticket)
  } catch (e) {
    error.value = e.response?.data?.error || 'Произошла ошибка'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="modal-overlay" @click.self="emit('close')">
    <div class="modal card">
      <button class="modal-close btn btn-ghost btn-sm" @click="emit('close')">✕</button>

      <template v-if="!success">
        <h3 class="mb-2">Регистрация на мероприятие</h3>
        <p class="text-muted text-sm mb-3">{{ event.title }}</p>

        <div v-if="event.is_paid" class="form-group mb-3">
          <label class="form-label">Тип билета</label>
          <select v-model="ticketType" class="form-select">
            <option value="free">Стандартный (бесплатный)</option>
            <option value="paid">Платный — 500 ₽</option>
            <option value="vip">VIP — 1 500 ₽</option>
          </select>
        </div>
        <p v-else class="alert alert-info mb-3">Это мероприятие бесплатное</p>

        <div v-if="error" class="alert alert-error mb-2">{{ error }}</div>

        <div class="flex gap-1">
          <button class="btn btn-primary w-full" :disabled="loading" @click="buy">
            {{ loading ? 'Загрузка...' : 'Зарегистрироваться' }}
          </button>
          <button class="btn btn-ghost" @click="emit('close')">Отмена</button>
        </div>
      </template>

      <template v-else>
        <div class="success-block text-center">
          <div style="font-size:3rem">🎉</div>
          <h3 class="mt-2">Вы зарегистрированы!</h3>
          <p class="text-muted mt-1">Ваш код: <strong>{{ ticket?.code }}</strong></p>
          <button class="btn btn-primary mt-3" @click="emit('close')">Закрыть</button>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,.4);
  display: flex; align-items: center; justify-content: center;
  z-index: 200; padding: 1rem;
}
.modal {
  width: 100%; max-width: 440px; padding: 2rem;
  position: relative;
}
.modal-close { position: absolute; top: 1rem; right: 1rem; }
</style>
