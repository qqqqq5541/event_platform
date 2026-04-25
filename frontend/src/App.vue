<script setup>
import { onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth.js'
import Navbar from '@/components/Navbar.vue'

const auth = useAuthStore()
onMounted(() => auth.fetchMe())
</script>

<template>
  <Navbar />
  <main class="main-content">
    <RouterView />
  </main>
</template>

<style>
.main-content {
  padding-top: var(--nav-h);
  min-height: calc(100vh - var(--nav-h));
}
</style>
