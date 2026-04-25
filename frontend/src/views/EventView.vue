<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/index.js'
import { useAuthStore } from '@/stores/auth.js'
import TicketModal from '@/components/TicketModal.vue'
import ReviewForm  from '@/components/ReviewForm.vue'

const route  = useRoute()
const router = useRouter()
const auth   = useAuthStore()

const event     = ref(null)
const reviews   = ref([])
const loading   = ref(true)
const error     = ref('')
const showModal = ref(false)
const isFav     = ref(false)
const hasTicket = ref(false)
const favLoading= ref(false)

const formattedDate = computed(() => {
  if (!event.value) return ''
  return new Date(event.value.date).toLocaleDateString('ru-RU', {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
  })
})

const statusMap = {
  published: { label: 'Опубликовано', cls: 'badge-success' },
  pending:   { label: 'На модерации', cls: 'badge-warning' },
  draft:     { label: 'Черновик',     cls: 'badge-neutral' },
  rejected:  { label: 'Отклонено',    cls: 'badge-danger'  },
}

onMounted(async () => {
  try {
    const { data } = await api.get(`/events/${route.params.id}`)
    event.value = data.event
    isFav.value = data.event.is_favourite || false

    const { data: rv } = await api.get(`/reviews/${route.params.id}`)
    reviews.value = rv.reviews

    if (auth.isLoggedIn) {
      const { data: tickets } = await api.get('/tickets/my')
      hasTicket.value = tickets.tickets.some(t => t.event_id === event.value.id)
    }
  } catch {
    error.value = 'Мероприятие не найдено'
  } finally {
    loading.value = false
  }
})

async function toggleFav() {
  if (!auth.isLoggedIn) return router.push('/login')
  favLoading.value = true
  try {
    const { data } = await api.post(`/events/${event.value.id}/favourite`)
    isFav.value = data.is_favourite
  } finally {
    favLoading.value = false
  }
}

function onBought() {
  showModal.value = false
  hasTicket.value = true
  event.value.participants_count++
}

function onReview(review) {
  reviews.value.unshift(review)
  hasTicket.value = false // скрываем форму
}
</script>

<template>
  <div v-if="loading" class="loading-center container mt-4"><div class="spinner" /></div>

  <div v-else-if="error" class="container mt-4">
    <div class="alert alert-error">{{ error }}</div>
    <button class="btn btn-outline mt-3" @click="router.push('/')">На главную</button>
  </div>

  <template v-else-if="event">
    <!-- Обложка -->
    <div class="event-hero" :style="event.cover_url ? `background-image:url(${event.cover_url})` : ''">
      <div class="event-hero-overlay">
        <div class="container">
          <button class="btn btn-ghost btn-sm back-btn" @click="router.back()">← Назад</button>
          <div class="flex flex-wrap gap-1 mt-2">
            <span v-for="tag in event.tags" :key="tag.id" class="badge badge-primary">{{ tag.name }}</span>
            <span :class="['badge', statusMap[event.status]?.cls || 'badge-neutral']">
              {{ statusMap[event.status]?.label || event.status }}
            </span>
          </div>
          <h1 class="event-hero-title mt-2">{{ event.title }}</h1>
          <div class="event-hero-meta flex flex-wrap gap-2 mt-2">
            <span v-if="event.city">📍 {{ event.city }}</span>
            <span>📅 {{ formattedDate }}</span>
            <span v-if="event.location">🏛 {{ event.location }}</span>
            <span>👥 {{ event.participants_count }} участников</span>
            <span v-if="event.average_rating">⭐ {{ event.average_rating }}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="container event-body">
      <!-- Основной контент -->
      <main class="event-main">
        <div v-if="event.description" class="card event-description">
          <h2 class="mb-2">О мероприятии</h2>
          <p style="white-space:pre-wrap; color:var(--c-text)">{{ event.description }}</p>
        </div>

        <!-- Отзывы -->
        <section class="mt-4">
          <h2 class="mb-2">Отзывы ({{ reviews.length }})</h2>

          <!-- Форма отзыва — только если есть билет и нет отзыва -->
          <ReviewForm
            v-if="auth.isLoggedIn && hasTicket"
            :eventId="event.id"
            class="mb-3"
            @submitted="onReview"
          />

          <div v-if="reviews.length" class="reviews-list">
            <div v-for="r in reviews" :key="r.id" class="review-item card">
              <div class="review-header">
                <strong>{{ r.user?.name }}</strong>
                <span class="stars-display">{{ '★'.repeat(r.rating) }}{{ '☆'.repeat(5-r.rating) }}</span>
                <span class="text-sm text-muted">{{ new Date(r.created_at).toLocaleDateString('ru-RU') }}</span>
              </div>
              <p v-if="r.text" class="mt-1">{{ r.text }}</p>
            </div>
          </div>
          <div v-else class="empty-state" style="padding:2rem">
            <p>Отзывов пока нет. Будьте первым!</p>
          </div>
        </section>
      </main>

      <!-- Боковая панель -->
      <aside class="event-sidebar">
        <div class="card event-action-card">
          <div class="event-price mb-3">
            <span v-if="event.is_paid" class="price-tag">Платное</span>
            <span v-else class="price-free">Бесплатно</span>
          </div>

          <div class="event-info-list mb-3">
            <div v-if="event.max_participants">
              <span class="text-sm text-muted">Мест осталось: </span>
              <strong>{{ Math.max(0, event.max_participants - event.participants_count) }}</strong>
            </div>
            <div>
              <span class="text-sm text-muted">Организатор: </span>
              <strong>{{ event.organizer?.name }}</strong>
            </div>
          </div>

          <template v-if="event.status === 'published'">
            <div v-if="hasTicket" class="alert alert-success mb-2">✓ Вы зарегистрированы</div>
            <button
              v-else
              class="btn btn-primary w-full btn-lg mb-2"
              @click="showModal = true"
            >
              {{ auth.isLoggedIn ? 'Зарегистрироваться' : 'Войти для регистрации' }}
            </button>
          </template>

          <button
            v-if="auth.isLoggedIn"
            class="btn w-full"
            :class="isFav ? 'btn-outline' : 'btn-ghost'"
            :disabled="favLoading"
            @click="toggleFav"
          >
            {{ isFav ? '♥ В избранном' : '♡ В избранное' }}
          </button>

          <!-- Ссылка на редактирование для организатора -->
          <RouterLink
            v-if="auth.isLoggedIn && (auth.isAdmin || (auth.isOrganizer && event.organizer?.id === auth.user?.id))"
            :to="`/events/${event.id}/edit`"
            class="btn btn-ghost w-full mt-2"
          >
            ✏ Редактировать
          </RouterLink>
        </div>
      </aside>
    </div>

    <TicketModal v-if="showModal" :event="event" @close="showModal=false" @bought="onBought" />
  </template>
</template>

<style scoped>
.event-hero {
  min-height: 320px; background: linear-gradient(135deg, var(--c-primary), #9b6dff);
  background-size: cover; background-position: center;
}
.event-hero-overlay {
  min-height: 320px; background: rgba(0,0,0,.45);
  display: flex; align-items: flex-end; padding-bottom: 2rem;
}
.back-btn { color: rgba(255,255,255,.85); }
.event-hero-title { font-size: 2rem; color: #fff; max-width: 700px; }
.event-hero-meta  { color: rgba(255,255,255,.8); font-size: .95rem; }

.event-body {
  display: grid; grid-template-columns: 1fr 320px;
  gap: 2rem; padding-top: 2rem; padding-bottom: 3rem;
  align-items: start;
}
.event-description { padding: 1.5rem; }

.event-sidebar { position: sticky; top: calc(var(--nav-h) + 1rem); }
.event-action-card { padding: 1.5rem; }

.price-tag  { font-size: 1.25rem; font-weight: 700; color: var(--c-warning); }
.price-free { font-size: 1.25rem; font-weight: 700; color: var(--c-success); }
.event-info-list { display: flex; flex-direction: column; gap: .5rem; }

.reviews-list { display: flex; flex-direction: column; gap: 1rem; }
.review-item { padding: 1rem; }
.review-header { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
.stars-display { color: var(--c-warning); letter-spacing: .1rem; }

@media (max-width: 900px) {
  .event-body { grid-template-columns: 1fr; }
  .event-sidebar { position: static; }
}
</style>
