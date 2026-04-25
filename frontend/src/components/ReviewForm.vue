<script setup>
import { ref } from 'vue'
import api from '@/api/index.js'

const props = defineProps({ eventId: { type: Number, required: true } })
const emit  = defineEmits(['submitted'])

const rating  = ref(5)
const text    = ref('')
const loading = ref(false)
const error   = ref('')

async function submit() {
  loading.value = true
  error.value   = ''
  try {
    const { data } = await api.post('/reviews/', {
      event_id: props.eventId,
      rating:   rating.value,
      text:     text.value || null,
    })
    emit('submitted', data.review)
    text.value = ''
  } catch (e) {
    error.value = e.response?.data?.error || 'Ошибка при отправке'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <form class="review-form card" @submit.prevent="submit">
    <h3 class="mb-2">Оставить отзыв</h3>

    <div class="form-group mb-2">
      <label class="form-label">Оценка</label>
      <div class="stars">
        <button
          v-for="n in 5" :key="n"
          type="button"
          class="star"
          :class="{ active: n <= rating }"
          @click="rating = n"
        >★</button>
      </div>
    </div>

    <div class="form-group mb-2">
      <label class="form-label">Комментарий (необязательно)</label>
      <textarea v-model="text" class="form-textarea" rows="3" placeholder="Поделитесь впечатлениями..." />
    </div>

    <div v-if="error" class="alert alert-error mb-2">{{ error }}</div>

    <button class="btn btn-primary" type="submit" :disabled="loading">
      {{ loading ? 'Отправка...' : 'Отправить отзыв' }}
    </button>
  </form>
</template>

<style scoped>
.review-form { padding: 1.5rem; }
.stars { display: flex; gap: .2rem; }
.star {
  font-size: 1.75rem; background: none; border: none;
  cursor: pointer; color: var(--c-border); transition: color .1s; line-height: 1;
}
.star.active,
.star:hover { color: var(--c-warning); }
</style>
