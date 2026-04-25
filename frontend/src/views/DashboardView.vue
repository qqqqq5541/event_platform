<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/index.js'
import StatsBadge from '@/components/StatsBadge.vue'

const router = useRouter()

const events  = ref([])
const loading = ref(true)
const tab     = ref('all')   // all | published | pending | draft

const statusTabs = [
  { k: 'all', l: 'Все' },
  { k: 'published', l: 'Опубликованные' },
  { k: 'pending',   l: 'На модерации' },
  { k: 'draft',     l: 'Черновики' },
  { k: 'rejected',  l: 'Отклонённые' },
]

const stats = ref({ total: 0, published: 0, tickets: 0, views: 0 })

onMounted(async () => {
  await loadEvents()
})

async function loadEvents() {
  loading.value = true
  try {
    const params = tab.value !== 'all' ? { status: tab.value } : {}
    const { data } = await api.get('/users/my-events', { params })
    events.value = data.events

    // Считаем суммарную статистику
    const all = tab.value === 'all' ? data.events : events.value
    stats.value = {
      total:     data.total,
      published: all.filter(e => e.status === 'published').length,
      tickets:   all.reduce((s, e) => s + (e.stats?.tickets_sold || 0), 0),
      views:     all.reduce((s, e) => s + (e.stats?.views || 0), 0),
    }
  } finally {
    loading.value = false
  }
}

async function deleteEvent(id) {
  if (!confirm('Удалить мероприятие?')) return
  await api.delete(`/events/${id}`)
  events.value = events.value.filter(e => e.id !== id)
}

const statusMap = {
  published: { label: 'Опубликовано', cls: 'badge-success' },
  pending:   { label: 'На модерации', cls: 'badge-warning' },
  draft:     { label: 'Черновик',     cls: 'badge-neutral' },
  rejected:  { label: 'Отклонено',    cls: 'badge-danger'  },
}
</script>

<template>
  <div class="container dashboard-page">
    <div class="dash-header flex justify-between items-center mb-3">
      <h2>Кабинет организатора</h2>
      <RouterLink to="/events/create" class="btn btn-primary">+ Создать мероприятие</RouterLink>
    </div>

    <!-- Статистика -->
    <div class="stats-row mb-4">
      <StatsBadge icon="🎯" :value="stats.total"     label="Всего мероприятий" color="primary" />
      <StatsBadge icon="✅" :value="stats.published"  label="Опубликованных"    color="success" />
      <StatsBadge icon="🎫" :value="stats.tickets"    label="Билетов продано"   color="warning" />
      <StatsBadge icon="👁" :value="stats.views"      label="Просмотров"        color="neutral" />
    </div>

    <!-- Табы статусов -->
    <div class="profile-tabs mb-3">
      <button
        v-for="t in statusTabs" :key="t.k"
        class="tab-btn" :class="{ active: tab === t.k }"
        @click="tab = t.k; loadEvents()"
      >{{ t.l }}</button>
    </div>

    <div v-if="loading" class="loading-center"><div class="spinner" /></div>

    <div v-else-if="events.length" class="events-table">
      <div class="events-table-header">
        <span>Мероприятие</span><span>Дата</span><span>Статус</span><span>Статистика</span><span></span>
      </div>
      <div v-for="e in events" :key="e.id" class="events-table-row card">
        <div class="event-cell-title">
          <strong>{{ e.title }}</strong>
          <span class="text-sm text-muted">{{ e.city }}</span>
        </div>
        <div class="text-sm text-muted">
          {{ new Date(e.date).toLocaleDateString('ru-RU') }}
        </div>
        <span :class="['badge', statusMap[e.status]?.cls || 'badge-neutral']">
          {{ statusMap[e.status]?.label || e.status }}
        </span>
        <div class="text-sm text-muted">
          👥 {{ e.stats?.tickets_sold }} · 👁 {{ e.stats?.views }} · ⭐ {{ e.stats?.avg_rating ?? '—' }}
        </div>
        <div class="flex gap-1">
          <RouterLink :to="`/events/${e.id}/edit`" class="btn btn-ghost btn-sm">✏</RouterLink>
          <RouterLink :to="`/events/${e.id}`"      class="btn btn-ghost btn-sm">👁</RouterLink>
          <button class="btn btn-danger btn-sm" @click="deleteEvent(e.id)">✕</button>
        </div>
      </div>
    </div>

    <div v-else class="empty-state card">
      <div class="icon">🎯</div>
      <h3>Нет мероприятий</h3>
      <p>Создайте своё первое мероприятие</p>
      <RouterLink to="/events/create" class="btn btn-primary mt-3">Создать</RouterLink>
    </div>
  </div>
</template>

<style scoped>
.dashboard-page { padding-top: 2rem; padding-bottom: 3rem; }
.stats-row { display: grid; grid-template-columns: repeat(4,1fr); gap: 1rem; }

.events-table { display: flex; flex-direction: column; gap: .75rem; }
.events-table-header {
  display: grid; grid-template-columns: 2fr 1fr 1fr 1.5fr 120px;
  gap: 1rem; padding: .5rem 1rem;
  font-size: .8rem; font-weight: 600; color: var(--c-text-2); text-transform: uppercase;
}
.events-table-row {
  display: grid; grid-template-columns: 2fr 1fr 1fr 1.5fr 120px;
  gap: 1rem; padding: 1rem; align-items: center;
}
.event-cell-title { display: flex; flex-direction: column; gap: .15rem; }

.tab-btn {
  padding: .5rem 1.1rem; border-radius: var(--radius-sm); border: 1.5px solid var(--c-border);
  background: var(--c-surface); cursor: pointer; font-size: .9rem; color: var(--c-text-2); transition: all .15s;
}
.tab-btn:hover  { border-color: var(--c-primary); color: var(--c-primary); }
.tab-btn.active { background: var(--c-primary); color: #fff; border-color: var(--c-primary); }
.profile-tabs { display: flex; gap: .5rem; flex-wrap: wrap; }

@media (max-width: 900px) {
  .stats-row { grid-template-columns: repeat(2,1fr); }
  .events-table-header { display: none; }
  .events-table-row { grid-template-columns: 1fr; }
}
</style>
