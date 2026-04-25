<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/index.js'
import { useAuthStore } from '@/stores/auth.js'
import TagSelector from '@/components/TagSelector.vue'
import EventCard   from '@/components/EventCard.vue'

const auth = useAuthStore()

const tab       = ref('info')   // info | tags | favourites | history
const saving    = ref(false)
const saved     = ref(false)
const error     = ref('')

const name      = ref('')
const city      = ref('')
const bio       = ref('')
const tagIds    = ref([])
const favourites= ref([])
const history   = ref([])

onMounted(async () => {
  const u = auth.user
  name.value   = u?.name   || ''
  city.value   = u?.city   || ''
  bio.value    = u?.bio    || ''
  tagIds.value = (u?.tags  || []).map(t => t.id)

  const [favRes, histRes] = await Promise.all([
    api.get('/users/favourites'),
    api.get('/users/history'),
  ])
  favourites.value = favRes.data.events
  history.value    = histRes.data.tickets
})

async function saveProfile() {
  saving.value = true; error.value = ''; saved.value = false
  try {
    const { data } = await api.put('/users/profile', { name: name.value, city: city.value, bio: bio.value })
    auth.user = data.user
    localStorage.setItem('user', JSON.stringify(data.user))
    saved.value = true
    setTimeout(() => saved.value = false, 3000)
  } catch (e) {
    error.value = e.response?.data?.error || 'Ошибка сохранения'
  } finally {
    saving.value = false
  }
}

async function saveTags() {
  saving.value = true; error.value = ''; saved.value = false
  try {
    await api.put('/users/tags', { tag_ids: tagIds.value })
    saved.value = true
    setTimeout(() => saved.value = false, 3000)
  } catch (e) {
    error.value = e.response?.data?.error || 'Ошибка сохранения'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="container profile-page">
    <div class="profile-header card mb-3">
      <div class="profile-avatar">{{ auth.user?.name?.[0] }}</div>
      <div>
        <h2>{{ auth.user?.name }}</h2>
        <p class="text-muted text-sm">{{ auth.user?.email }}</p>
        <div class="flex gap-1 mt-1">
          <span class="badge badge-primary">{{ auth.user?.role }}</span>
          <span v-if="auth.user?.subscription === 'pro'" class="badge badge-warning">Pro</span>
        </div>
      </div>
    </div>

    <div class="profile-tabs mb-3">
      <button v-for="t in [{k:'info',l:'Профиль'},{k:'tags',l:'Интересы'},{k:'favourites',l:'Избранное'},{k:'history',l:'История'}]"
        :key="t.k" class="tab-btn" :class="{active:tab===t.k}" @click="tab=t.k">
        {{ t.l }}
      </button>
    </div>

    <!-- Профиль -->
    <div v-if="tab==='info'" class="card form-card">
      <h3 class="mb-3">Личные данные</h3>
      <div v-if="error"  class="alert alert-error mb-2">{{ error }}</div>
      <div v-if="saved"  class="alert alert-success mb-2">Сохранено!</div>
      <div class="form-group mb-2">
        <label class="form-label">Имя</label>
        <input v-model="name" class="form-input" />
      </div>
      <div class="form-group mb-2">
        <label class="form-label">Город</label>
        <input v-model="city" class="form-input" placeholder="Москва" />
      </div>
      <div class="form-group mb-3">
        <label class="form-label">О себе</label>
        <textarea v-model="bio" class="form-textarea" rows="3" />
      </div>
      <button class="btn btn-primary" :disabled="saving" @click="saveProfile">
        {{ saving ? 'Сохраняем...' : 'Сохранить' }}
      </button>
    </div>

    <!-- Теги -->
    <div v-if="tab==='tags'" class="card form-card">
      <h3 class="mb-2">Интересы и предпочтения</h3>
      <div v-if="error"  class="alert alert-error mb-2">{{ error }}</div>
      <div v-if="saved"  class="alert alert-success mb-2">Теги обновлены!</div>
      <TagSelector v-model="tagIds" />
      <button class="btn btn-primary mt-3" :disabled="saving" @click="saveTags">
        {{ saving ? 'Сохраняем...' : 'Сохранить интересы' }}
      </button>
    </div>

    <!-- Избранное -->
    <div v-if="tab==='favourites'">
      <div v-if="favourites.length" class="events-grid">
        <EventCard v-for="e in favourites" :key="e.id" :event="e" />
      </div>
      <div v-else class="empty-state"><div class="icon">♡</div><p>Нет избранных мероприятий</p></div>
    </div>

    <!-- История -->
    <div v-if="tab==='history'">
      <div v-if="history.length" class="tickets-list">
        <div v-for="t in history" :key="t.id" class="ticket-item card">
          <div>
            <strong>{{ t.event?.title }}</strong>
            <p class="text-sm text-muted">
              {{ t.event?.city }} · {{ new Date(t.event?.date).toLocaleDateString('ru-RU') }}
            </p>
          </div>
          <div class="text-right">
            <span class="badge" :class="t.ticket_type==='free'?'badge-success':'badge-warning'">
              {{ t.ticket_type }}
            </span>
            <p class="text-sm text-muted mt-1">Код: {{ t.code }}</p>
          </div>
        </div>
      </div>
      <div v-else class="empty-state"><div class="icon">🎫</div><p>Нет купленных билетов</p></div>
    </div>
  </div>
</template>

<style scoped>
.profile-page { padding-top: 2rem; padding-bottom: 3rem; max-width: 860px; }
.profile-header { display: flex; align-items: center; gap: 1.5rem; padding: 1.5rem; }
.profile-avatar {
  width: 72px; height: 72px; border-radius: 50%;
  background: var(--c-primary); color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 2rem; font-weight: 700; flex-shrink: 0;
}
.profile-tabs { display: flex; gap: .5rem; flex-wrap: wrap; }
.tab-btn {
  padding: .5rem 1.1rem; border-radius: var(--radius-sm); border: 1.5px solid var(--c-border);
  background: var(--c-surface); cursor: pointer; font-size: .9rem; color: var(--c-text-2); transition: all .15s;
}
.tab-btn:hover  { border-color: var(--c-primary); color: var(--c-primary); }
.tab-btn.active { background: var(--c-primary); color: #fff; border-color: var(--c-primary); }

.form-card { padding: 1.5rem; max-width: 520px; }
.events-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px,1fr)); gap: 1.5rem; }
.tickets-list { display: flex; flex-direction: column; gap: 1rem; }
.ticket-item { display: flex; justify-content: space-between; align-items: center; padding: 1rem 1.25rem; }
</style>
