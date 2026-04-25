<script setup>
import { ref, onMounted } from 'vue'
import api from '@/api/index.js'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:modelValue'])

const allTags  = ref([])
const selected = ref([...props.modelValue])

onMounted(async () => {
  const { data } = await api.get('/events/tags')
  allTags.value  = data.tags
  // Инициализируем из prop (ждём когда они загрузятся извне)
  selected.value = [...props.modelValue]
})

function toggle(tagId) {
  const idx = selected.value.indexOf(tagId)
  if (idx === -1) selected.value.push(tagId)
  else            selected.value.splice(idx, 1)
  emit('update:modelValue', [...selected.value])
}
</script>

<template>
  <div class="tag-selector">
    <p class="form-hint mb-1">Выберите интересующие вас темы — мы подберём мероприятия</p>
    <div class="flex flex-wrap gap-1">
      <button
        v-for="tag in allTags"
        :key="tag.id"
        type="button"
        class="tag-btn"
        :class="{ active: selected.includes(tag.id) }"
        @click="toggle(tag.id)"
      >
        {{ tag.name }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.tag-btn {
  padding: .35rem .9rem; border-radius: 999px; font-size: .88rem;
  border: 1.5px solid var(--c-border); background: var(--c-surface);
  cursor: pointer; color: var(--c-text-2); transition: all .15s;
}
.tag-btn:hover  { border-color: var(--c-primary); color: var(--c-primary); }
.tag-btn.active { background: var(--c-primary); color: #fff; border-color: var(--c-primary); }
</style>
