<script setup>
defineProps({
  label:  { type: String, required: true },
  value:  { type: [String, Number], required: true },
  icon:   { type: String, default: '' },
  color:  { type: String, default: 'primary' }, // primary | success | warning | neutral
})
</script>

<template>
  <div class="stats-badge" :class="`stats-${color}`">
    <span class="stats-icon">{{ icon }}</span>
    <div>
      <div class="stats-value">{{ value }}</div>
      <div class="stats-label">{{ label }}</div>
    </div>
  </div>
</template>

<style scoped>
.stats-badge {
  display: flex; align-items: center; gap: .75rem;
  padding: 1rem 1.25rem; border-radius: var(--radius);
  background: var(--c-surface); border: 1px solid var(--c-border);
}
.stats-icon { font-size: 1.75rem; }
.stats-value { font-size: 1.5rem; font-weight: 700; color: var(--c-text); line-height: 1; }
.stats-label { font-size: .8rem; color: var(--c-text-2); margin-top: .2rem; }

.stats-primary .stats-value { color: var(--c-primary); }
.stats-success .stats-value { color: var(--c-success); }
.stats-warning .stats-value { color: var(--c-warning); }
</style>
