<script setup>
import { ref, watch, onMounted } from 'vue'
import { useEventsStore } from '@/stores/events.js'
import { useAuthStore }   from '@/stores/auth.js'
import EventCard  from '@/components/EventCard.vue'
import TagFilter  from '@/components/TagFilter.vue'

const store = useEventsStore()
const auth  = useAuthStore()

const search   = ref(store.filters.search)
const city     = ref(store.filters.city)
const isPaid   = ref(store.filters.is_paid)
const tagIds   = ref([...store.filters.tags])

let searchTimer = null

onMounted(() => store.fetchEvents())

watch(tagIds,  (v) => { store.setFilter('tags', v);    store.fetchEvents() })
watch(isPaid,  (v) => { store.setFilter('is_paid', v); store.fetchEvents() })

function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    store.setFilter('search', search.value)
    store.setFilter('city', city.value)
    store.fetchEvents()
  }, 400)
}

function reset() {
  search.value = ''; city.value = ''; isPaid.value = ''; tagIds.value = []
  store.resetFilters()
  store.fetchEvents()
}

function goPage(p) {
  store.filters.page = p
  store.fetchEvents()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>

<template>
  <div class="home-page">
    <!-- Hero -->
    <section class="hero">
      <div class="container">
        <h1>Найди своё мероприятие</h1>
        <p class="hero-sub">
          {{ auth.isLoggedIn
            ? `Добро пожаловать, ${auth.user?.name?.split(' ')[0]}! Мы подобрали события по вашим интересам.`
            : 'Конференции, концерты, воркшопы и многое другое — всё в одном месте.' }}
        </p>
        <div class="hero-search">
          <input
            v-model="search" class="form-input" placeholder="Поиск мероприятий..."
            @input="onSearch"
          />
          <input
            v-model="city" class="form-input" placeholder="Город"
            @input="onSearch" style="max-width:180px"
          />
          <select v-model="isPaid" class="form-select" style="max-width:160px" @change="onSearch">
            <option value="">Все типы</option>
            <option value="false">Бесплатные</option>
            <option value="true">Платные</option>
          </select>
        </div>
      </div>
    </section>

    <div class="container page-body">
      <aside class="sidebar">
        <TagFilter v-model="tagIds" />
        <button v-if="search||city||isPaid||tagIds.length" class="btn btn-ghost btn-sm w-full mt-2" @click="reset">
          Сбросить всё
        </button>
      </aside>

      <section class="events-section">
        <div v-if="store.loading" class="loading-center"><div class="spinner" /></div>

        <template v-else-if="store.events.length">
          <p class="results-count text-muted text-sm mb-2">
            Найдено: {{ store.total }} мероприятий
          </p>
          <div class="events-grid">
            <EventCard v-for="e in store.events" :key="e.id" :event="e" />
          </div>

          <!-- Пагинация -->
          <div v-if="store.pages > 1" class="pagination">
            <button :disabled="store.filters.page <= 1" @click="goPage(store.filters.page - 1)">‹</button>
            <button
              v-for="p in store.pages" :key="p"
              :class="{ active: store.filters.page === p }"
              @click="goPage(p)"
            >{{ p }}</button>
            <button :disabled="store.filters.page >= store.pages" @click="goPage(store.filters.page + 1)">›</button>
          </div>
        </template>

        <div v-else class="empty-state">
          <div class="icon">🔍</div>
          <h3>Ничего не найдено</h3>
          <p>Попробуйте изменить фильтры или сбросить поиск</p>
          <button class="btn btn-outline mt-3" @click="reset">Сбросить фильтры</button>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.hero {
  background: linear-gradient(135deg, var(--c-primary) 0%, #9b6dff 100%);
  color: #fff; padding: 3rem 0 2.5rem;
}
.hero h1 { color: #fff; margin-bottom: .5rem; }
.hero-sub { color: rgba(255,255,255,.85); max-width: 560px; margin-bottom: 1.5rem; }
.hero-search { display: flex; gap: .75rem; flex-wrap: wrap; }
.hero-search .form-input,
.hero-search .form-select { flex: 1; min-width: 180px; }

.page-body {
  display: grid;
  grid-template-columns: 240px 1fr;
  gap: 2rem; padding-top: 2rem; padding-bottom: 3rem;
}

.sidebar {
  position: sticky; top: calc(var(--nav-h) + 1rem);
  align-self: start;
}

.events-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1.5rem;
}
.results-count { margin-bottom: .75rem; }

@media (max-width: 900px) {
  .page-body { grid-template-columns: 1fr; }
  .sidebar { position: static; }
}
</style>
