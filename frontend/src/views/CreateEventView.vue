<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import api from '@/api/index.js'
import { useAuthStore } from '@/stores/auth.js'
import TagSelector from '@/components/TagSelector.vue'

const router = useRouter()
const route  = useRoute()
const auth   = useAuthStore()

const isEdit = computed(() => !!route.params.id && route.name === 'edit-event')
const title  = computed(() => isEdit.value ? 'Редактировать мероприятие' : 'Создать мероприятие')

const form = ref({
  title: '', description: '', city: '', location: '',
  date: '', is_paid: false, max_participants: '',
  cover_url: '', tag_ids: [],
})
const error   = ref('')
const loading = ref(false)

onMounted(async () => {
  if (isEdit.value) {
    const { data } = await api.get(`/events/${route.params.id}`)
    const e = data.event
    form.value = {
      title:           e.title,
      description:     e.description || '',
      city:            e.city || '',
      location:        e.location || '',
      date:            e.date?.slice(0, 16) || '',
      is_paid:         e.is_paid,
      max_participants:e.max_participants || '',
      cover_url:       e.cover_url || '',
      tag_ids:         e.tags.map(t => t.id),
    }
  }
})

async function submit() {
  loading.value = true; error.value = ''
  try {
    const payload = { ...form.value }
    if (!payload.max_participants) delete payload.max_participants
    if (!payload.cover_url) delete payload.cover_url

    if (isEdit.value) {
      await api.put(`/events/${route.params.id}`, payload)
      router.push(`/events/${route.params.id}`)
    } else {
      const { data } = await api.post('/events/', payload)
      router.push(`/events/${data.event.id}`)
    }
  } catch (e) {
    const details = e.response?.data?.details
    if (details) error.value = Object.values(details).flat().join(', ')
    else         error.value = e.response?.data?.error || 'Ошибка сохранения'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="container create-page">
    <div class="create-header mb-3">
      <button class="btn btn-ghost btn-sm" @click="router.back()">← Назад</button>
      <h2>{{ title }}</h2>
    </div>

    <div v-if="auth.user?.subscription === 'free'" class="alert alert-info mb-3">
      На тарифе <strong>Free</strong>: только бесплатные мероприятия, максимум 100 участников.
      Перейдите на <strong>Pro</strong> для снятия ограничений.
    </div>

    <div v-if="error" class="alert alert-error mb-3">{{ error }}</div>

    <form class="create-form" @submit.prevent="submit">
      <div class="card form-section">
        <h3 class="mb-3">Основная информация</h3>
        <div class="form-group mb-2">
          <label class="form-label">Название *</label>
          <input v-model="form.title" class="form-input" placeholder="Название мероприятия" required />
        </div>
        <div class="form-group mb-2">
          <label class="form-label">Описание</label>
          <textarea v-model="form.description" class="form-textarea" rows="5"
            placeholder="Расскажите о мероприятии подробнее..." />
        </div>
        <div class="grid-2">
          <div class="form-group">
            <label class="form-label">Город</label>
            <input v-model="form.city" class="form-input" placeholder="Москва" />
          </div>
          <div class="form-group">
            <label class="form-label">Место проведения</label>
            <input v-model="form.location" class="form-input" placeholder="Адрес или название площадки" />
          </div>
        </div>
      </div>

      <div class="card form-section">
        <h3 class="mb-3">Дата и участники</h3>
        <div class="grid-2">
          <div class="form-group">
            <label class="form-label">Дата и время *</label>
            <input v-model="form.date" type="datetime-local" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">Лимит участников</label>
            <input v-model="form.max_participants" type="number" class="form-input"
              placeholder="Без ограничений" min="1" :max="auth.user?.subscription==='free'?100:undefined" />
          </div>
        </div>

        <div class="form-group mt-2">
          <label class="form-label">Тип мероприятия</label>
          <div class="type-toggle">
            <button type="button" class="type-btn" :class="{active:!form.is_paid}" @click="form.is_paid=false">
              Бесплатное
            </button>
            <button
              type="button" class="type-btn" :class="{active:form.is_paid}"
              :disabled="auth.user?.subscription==='free'"
              @click="form.is_paid=true"
            >
              Платное {{ auth.user?.subscription==='free' ? '(Pro)' : '' }}
            </button>
          </div>
        </div>
      </div>

      <div class="card form-section">
        <h3 class="mb-2">Теги</h3>
        <TagSelector v-model="form.tag_ids" />
      </div>

      <div class="card form-section">
        <h3 class="mb-2">Обложка</h3>
        <div class="form-group">
          <label class="form-label">URL изображения (необязательно)</label>
          <input v-model="form.cover_url" class="form-input" placeholder="https://..." type="url" />
        </div>
      </div>

      <div class="form-actions">
        <button type="submit" class="btn btn-primary btn-lg" :disabled="loading">
          {{ loading ? 'Сохранение...' : (isEdit ? 'Сохранить изменения' : 'Создать мероприятие') }}
        </button>
        <button type="button" class="btn btn-ghost btn-lg" @click="router.back()">Отмена</button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.create-page { max-width: 780px; padding-top: 2rem; padding-bottom: 3rem; }
.create-header { display: flex; align-items: center; gap: 1rem; }
.create-form { display: flex; flex-direction: column; gap: 1.5rem; }
.form-section { padding: 1.5rem; }
.form-actions { display: flex; gap: 1rem; }

.type-toggle { display: flex; gap: .75rem; }
.type-btn {
  flex: 1; padding: .75rem; border-radius: var(--radius-sm);
  border: 1.5px solid var(--c-border); background: var(--c-surface);
  cursor: pointer; font-size: .9rem; color: var(--c-text-2); transition: all .15s;
}
.type-btn:hover  { border-color: var(--c-primary); color: var(--c-primary); }
.type-btn.active { border-color: var(--c-primary); background: rgba(108,71,255,.06); color: var(--c-primary); font-weight: 600; }
.type-btn:disabled { opacity: .4; cursor: not-allowed; }
</style>
