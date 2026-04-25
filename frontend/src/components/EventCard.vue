<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  event: { type: Object, required: true },
})

const router = useRouter()

const formattedDate = computed(() => {
  const d = new Date(props.event.date)
  return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })
})

const statusMap = {
  published: { label: 'Опубликовано', cls: 'badge-success' },
  pending:   { label: 'На модерации', cls: 'badge-warning' },
  draft:     { label: 'Черновик',     cls: 'badge-neutral' },
  rejected:  { label: 'Отклонено',    cls: 'badge-danger'  },
}

const statusInfo = computed(() => statusMap[props.event.status] || statusMap.draft)

const placeholderColors = ['#6c47ff','#ff6b35','#22c55e','#f59e0b','#06b6d4']
const coverBg = computed(() => {
  const idx = props.event.id % placeholderColors.length
  return placeholderColors[idx]
})
</script>

<template>
  <article class="event-card card" @click="router.push(`/events/${event.id}`)">
    <div class="event-cover" :style="event.cover_url ? '' : `background:${coverBg}`">
      <img v-if="event.cover_url" :src="event.cover_url" :alt="event.title" />
      <div v-else class="cover-placeholder">
        <span>{{ event.title[0] }}</span>
      </div>
      <div class="cover-badges">
        <span v-if="event.is_paid" class="badge badge-warning">Платное</span>
        <span v-else class="badge badge-success">Бесплатно</span>
        <span v-if="event.status !== 'published'" :class="['badge', statusInfo.cls]">
          {{ statusInfo.label }}
        </span>
      </div>
    </div>

    <div class="event-body">
      <div class="event-tags flex flex-wrap gap-1 mb-1">
        <span v-for="tag in event.tags.slice(0,3)" :key="tag.id" class="badge badge-primary">
          {{ tag.name }}
        </span>
      </div>

      <h3 class="event-title">{{ event.title }}</h3>

      <div class="event-meta text-sm text-muted mt-1">
        <span v-if="event.city">📍 {{ event.city }}</span>
        <span>📅 {{ formattedDate }}</span>
      </div>

      <div class="event-footer mt-2">
        <div class="event-stats text-sm text-muted">
          <span>👥 {{ event.participants_count }}</span>
          <span v-if="event.average_rating">⭐ {{ event.average_rating }}</span>
          <span>👁 {{ event.views_count }}</span>
        </div>
        <span class="event-organizer text-sm text-muted">
          {{ event.organizer?.name }}
        </span>
      </div>
    </div>
  </article>
</template>

<style scoped>
.event-card {
  cursor: pointer;
  transition: transform .2s, box-shadow .2s;
  display: flex; flex-direction: column;
}
.event-card:hover { transform: translateY(-4px); box-shadow: var(--shadow-md); }

.event-cover {
  position: relative; height: 180px; overflow: hidden;
}
.event-cover img { width: 100%; height: 100%; object-fit: cover; }

.cover-placeholder {
  width: 100%; height: 100%;
  display: flex; align-items: center; justify-content: center;
  font-size: 3rem; font-weight: 700; color: rgba(255,255,255,.6);
}

.cover-badges {
  position: absolute; top: .75rem; left: .75rem;
  display: flex; gap: .4rem; flex-wrap: wrap;
}

.event-body { padding: 1rem; flex: 1; display: flex; flex-direction: column; }

.event-title {
  font-size: 1rem; font-weight: 600; line-height: 1.4;
  color: var(--c-text);
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
  overflow: hidden;
}

.event-meta { display: flex; gap: 1rem; flex-wrap: wrap; }

.event-footer {
  display: flex; justify-content: space-between; align-items: center;
  margin-top: auto; padding-top: .75rem;
  border-top: 1px solid var(--c-border);
}
.event-stats { display: flex; gap: .75rem; }
</style>
