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
})

function toggle(tagId) {
  const idx = selected.value.indexOf(tagId)
  if (idx === -1) selected.value.push(tagId)
  else            selected.value.splice(idx, 1)
  emit('update:modelValue', [...selected.value])
}

function clear() {
  selected.value = []
  emit('update:modelValue', [])
}
</script>

<template>
  <div class="tag-filter">
    <div class="tag-filter-header">
      <span class="text-sm font-bold">Теги</span>
      <button v-if="selected.length" class="btn btn-ghost btn-sm" @click="clear">Сбросить</button>
    </div>
    <div class="tags-list flex flex-wrap gap-1 mt-1">
      <button
        v-for="tag in allTags"
        :key="tag.id"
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
.tag-filter-header { display: flex; justify-content: space-between; align-items: center; }
.tag-btn {
  padding: .3rem .8rem; border-radius: 999px; font-size: .82rem;
  border: 1.5px solid var(--c-border); background: var(--c-surface);
  cursor: pointer; color: var(--c-text-2); transition: all .15s;
}
.tag-btn:hover  { border-color: var(--c-primary); color: var(--c-primary); }
.tag-btn.active { background: var(--c-primary); color: #fff; border-color: var(--c-primary); }
</style>
