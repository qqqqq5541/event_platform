import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/api/index.js'

export const useEventsStore = defineStore('events', () => {
  const events   = ref([])
  const total    = ref(0)
  const pages    = ref(0)
  const loading  = ref(false)
  const filters  = ref({ search: '', city: '', tags: [], is_paid: '', page: 1, per_page: 12 })

  async function fetchEvents(overrides = {}) {
    loading.value = true
    const params = { ...filters.value, ...overrides }

    // Убираем пустые значения
    Object.keys(params).forEach(k => {
      if (params[k] === '' || params[k] === null) delete params[k]
    })
    if (Array.isArray(params.tags) && params.tags.length) {
      params.tags = params.tags.join(',')
    } else {
      delete params.tags
    }

    try {
      const { data } = await api.get('/events/', { params })
      events.value = data.events
      total.value  = data.total
      pages.value  = data.pages
      return data
    } finally {
      loading.value = false
    }
  }

  function setFilter(key, value) {
    filters.value[key] = value
    filters.value.page = 1
  }

  function resetFilters() {
    filters.value = { search: '', city: '', tags: [], is_paid: '', page: 1, per_page: 12 }
  }

  return { events, total, pages, loading, filters, fetchEvents, setFilter, resetFilters }
})
