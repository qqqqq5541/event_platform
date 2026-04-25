<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/index.js'
import StatsBadge from '@/components/StatsBadge.vue'

const tab       = ref('analytics') // analytics | users | moderation
const analytics = ref(null)
const users     = ref([])
const pendingEvents = ref([])
const loading   = ref(false)
const search    = ref('')
const roleFilter= ref('')
let searchTimer = null

onMounted(() => loadTab())

async function loadTab() {
  loading.value = true
  try {
    if (tab.value === 'analytics') {
      const { data } = await api.get('/admin/analytics')
      analytics.value = data
    } else if (tab.value === 'users') {
      await loadUsers()
    } else if (tab.value === 'moderation') {
      const { data } = await api.get('/admin/events', { params: { status: 'pending', per_page: 50 } })
      pendingEvents.value = data.events
    }
  } finally { loading.value = false }
}

async function loadUsers() {
  const params = {}
  if (search.value)     params.search = search.value
  if (roleFilter.value) params.role   = roleFilter.value
  const { data } = await api.get('/admin/users', { params })
  users.value = data.users
}

function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadUsers, 400)
}

async function toggleBlock(user) {
  await api.put(`/admin/users/${user.id}`, { is_blocked: !user.is_blocked })
  user.is_blocked = !user.is_blocked
}

async function changeRole(user, role) {
  await api.put(`/admin/users/${user.id}`, { role })
  user.role = role
}

async function changeSub(user, sub) {
  await api.put(`/admin/users/${user.id}`, { subscription: sub })
  user.subscription = sub
}

async function moderate(eventId, action) {
  await api.put(`/admin/events/${eventId}/moderate`, { action })
  pendingEvents.value = pendingEvents.value.filter(e => e.id !== eventId)
}

const tabs = [
  { k: 'analytics',  l: '📊 Аналитика'   },
  { k: 'users',      l: '👥 Пользователи' },
  { k: 'moderation', l: '🔍 Модерация'    },
]
</script>

<template>
  <div class="container admin-page">
    <h2 class="mb-3">Панель администратора</h2>

    <div class="profile-tabs mb-4">
      <button
        v-for="t in tabs" :key="t.k"
        class="tab-btn" :class="{ active: tab === t.k }"
        @click="tab = t.k; loadTab()"
      >{{ t.l }}</button>
    </div>

    <div v-if="loading" class="loading-center"><div class="spinner" /></div>

    <!-- Аналитика -->
    <template v-else-if="tab === 'analytics' && analytics">
      <div class="stats-grid mb-4">
        <StatsBadge icon="👥" :value="analytics.users.total"         label="Пользователей"   color="primary" />
        <StatsBadge icon="🎯" :value="analytics.events.total"        label="Мероприятий"      color="success" />
        <StatsBadge icon="🎫" :value="analytics.tickets.total"       label="Билетов"          color="warning" />
        <StatsBadge icon="⭐" :value="analytics.reviews.avg_rating || '—'" label="Средний рейтинг" color="neutral" />
      </div>

      <div class="grid-2">
        <div class="card analytic-card">
          <h3 class="mb-2">Пользователи по ролям</h3>
          <div v-for="(count, role) in analytics.users.by_role" :key="role" class="analytic-row">
            <span class="badge badge-primary">{{ role }}</span>
            <strong>{{ count }}</strong>
          </div>
          <div class="analytic-row mt-2">
            <span class="text-sm text-muted">Pro-подписчиков:</span>
            <strong>{{ analytics.users.pro_count }}</strong>
          </div>
          <div class="analytic-row">
            <span class="text-sm text-muted">Заблокированных:</span>
            <strong>{{ analytics.users.blocked }}</strong>
          </div>
        </div>

        <div class="card analytic-card">
          <h3 class="mb-2">Мероприятия по статусам</h3>
          <div v-for="(count, status) in analytics.events.by_status" :key="status" class="analytic-row">
            <span class="text-sm">{{ status }}</span>
            <strong>{{ count }}</strong>
          </div>
          <div class="analytic-row mt-2">
            <span class="text-sm text-muted">Просмотров всего:</span>
            <strong>{{ analytics.events.total_views }}</strong>
          </div>
        </div>
      </div>

      <div class="card analytic-card mt-3">
        <h3 class="mb-2">Топ мероприятий по просмотрам</h3>
        <div v-for="(e, i) in analytics.top_events" :key="e.id" class="analytic-row">
          <span class="text-muted text-sm">{{ i + 1 }}.</span>
          <RouterLink :to="`/events/${e.id}`" class="flex-1">{{ e.title }}</RouterLink>
          <span class="badge badge-neutral">{{ e.views }} 👁</span>
        </div>
      </div>
    </template>

    <!-- Пользователи -->
    <template v-else-if="tab === 'users'">
      <div class="users-filters mb-3">
        <input v-model="search" class="form-input" placeholder="Поиск по имени или email" @input="onSearch" style="max-width:300px" />
        <select v-model="roleFilter" class="form-select" style="max-width:160px" @change="loadUsers">
          <option value="">Все роли</option>
          <option value="participant">participant</option>
          <option value="organizer">organizer</option>
          <option value="admin">admin</option>
        </select>
      </div>

      <div class="users-list">
        <div v-for="u in users" :key="u.id" class="user-row card">
          <div class="user-info">
            <strong>{{ u.name }}</strong>
            <span class="text-sm text-muted">{{ u.email }}</span>
          </div>
          <span class="badge badge-primary">{{ u.role }}</span>
          <span :class="['badge', u.subscription==='pro' ? 'badge-warning' : 'badge-neutral']">
            {{ u.subscription }}
          </span>
          <span v-if="u.is_blocked" class="badge badge-danger">Заблокирован</span>

          <div class="user-actions flex gap-1">
            <select class="form-select form-select-sm" :value="u.role" @change="changeRole(u, $event.target.value)">
              <option value="participant">participant</option>
              <option value="organizer">organizer</option>
              <option value="admin">admin</option>
            </select>
            <select class="form-select form-select-sm" :value="u.subscription" @change="changeSub(u, $event.target.value)">
              <option value="free">free</option>
              <option value="pro">pro</option>
            </select>
            <button
              class="btn btn-sm"
              :class="u.is_blocked ? 'btn-outline' : 'btn-danger'"
              @click="toggleBlock(u)"
            >
              {{ u.is_blocked ? 'Разблокировать' : 'Блокировать' }}
            </button>
          </div>
        </div>
      </div>
    </template>

    <!-- Модерация -->
    <template v-else-if="tab === 'moderation'">
      <div v-if="pendingEvents.length" class="moderation-list">
        <div v-for="e in pendingEvents" :key="e.id" class="moderation-item card">
          <div class="mod-info">
            <strong>{{ e.title }}</strong>
            <p class="text-sm text-muted">
              {{ e.city }} · {{ new Date(e.date).toLocaleDateString('ru-RU') }}
              · Организатор: {{ e.organizer?.name }}
            </p>
            <p v-if="e.description" class="text-sm mt-1" style="max-width:600px">
              {{ e.description?.slice(0, 200) }}...
            </p>
            <div class="flex flex-wrap gap-1 mt-1">
              <span v-for="tag in e.tags" :key="tag.id" class="badge badge-primary badge-sm">{{ tag.name }}</span>
            </div>
          </div>
          <div class="mod-actions flex gap-1">
            <RouterLink :to="`/events/${e.id}`" class="btn btn-ghost btn-sm">Просмотр</RouterLink>
            <button class="btn btn-primary btn-sm" @click="moderate(e.id, 'approve')">✓ Одобрить</button>
            <button class="btn btn-danger  btn-sm" @click="moderate(e.id, 'reject')">✕ Отклонить</button>
          </div>
        </div>
      </div>
      <div v-else class="empty-state card">
        <div class="icon">✅</div>
        <h3>Очередь пуста</h3>
        <p>Нет мероприятий на модерации</p>
      </div>
    </template>
  </div>
</template>

<style scoped>
.admin-page { padding-top: 2rem; padding-bottom: 3rem; }
.stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }

.analytic-card { padding: 1.25rem; }
.analytic-row { display: flex; justify-content: space-between; align-items: center; padding: .4rem 0; border-bottom: 1px solid var(--c-border); }
.analytic-row:last-child { border-bottom: none; }

.users-filters { display: flex; gap: .75rem; flex-wrap: wrap; }
.users-list { display: flex; flex-direction: column; gap: .75rem; }
.user-row {
  display: flex; align-items: center; gap: 1rem; padding: 1rem 1.25rem; flex-wrap: wrap;
}
.user-info { display: flex; flex-direction: column; flex: 1; min-width: 200px; }
.user-actions { margin-left: auto; }
.form-select-sm { padding: .35rem .65rem; font-size: .82rem; width: auto; }

.moderation-list { display: flex; flex-direction: column; gap: 1rem; }
.moderation-item { display: flex; justify-content: space-between; align-items: flex-start; gap: 1.5rem; padding: 1.25rem; }
.mod-info { flex: 1; }
.mod-actions { flex-shrink: 0; display: flex; flex-direction: column; gap: .5rem; }

.tab-btn {
  padding: .5rem 1.1rem; border-radius: var(--radius-sm); border: 1.5px solid var(--c-border);
  background: var(--c-surface); cursor: pointer; font-size: .9rem; color: var(--c-text-2); transition: all .15s;
}
.tab-btn:hover  { border-color: var(--c-primary); color: var(--c-primary); }
.tab-btn.active { background: var(--c-primary); color: #fff; border-color: var(--c-primary); }
.profile-tabs { display: flex; gap: .5rem; flex-wrap: wrap; }

@media (max-width: 900px) {
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .moderation-item { flex-direction: column; }
  .mod-actions { flex-direction: row; }
}
</style>
