<script setup>
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth.js'

const auth   = useAuthStore()
const router = useRouter()
const menuOpen = ref(false)

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <header class="navbar">
    <div class="container navbar-inner">
      <RouterLink class="logo" to="/">
        <span class="logo-icon">◆</span>
        EventHub
      </RouterLink>

      <nav class="nav-links" :class="{ open: menuOpen }">
        <RouterLink to="/" @click="menuOpen=false">Мероприятия</RouterLink>

        <template v-if="auth.isLoggedIn">
          <RouterLink to="/profile" @click="menuOpen=false">Профиль</RouterLink>
          <RouterLink v-if="auth.isOrganizer || auth.isAdmin" to="/dashboard" @click="menuOpen=false">Кабинет</RouterLink>
          <RouterLink v-if="auth.isAdmin" to="/admin" @click="menuOpen=false">Админ</RouterLink>
        </template>
      </nav>

      <div class="nav-actions">
        <template v-if="auth.isLoggedIn">
          <span class="nav-user">{{ auth.user?.name?.split(' ')[0] }}</span>
          <button class="btn btn-ghost btn-sm" @click="handleLogout">Выйти</button>
        </template>
        <template v-else>
          <RouterLink class="btn btn-ghost btn-sm" to="/login">Войти</RouterLink>
          <RouterLink class="btn btn-primary btn-sm" to="/register">Регистрация</RouterLink>
        </template>

        <button class="burger" @click="menuOpen = !menuOpen" aria-label="Меню">
          <span /><span /><span />
        </button>
      </div>
    </div>
  </header>
</template>

<style scoped>
.navbar {
  position: fixed; top: 0; left: 0; right: 0; z-index: 100;
  height: var(--nav-h);
  background: rgba(255,255,255,.95);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--c-border);
}
.navbar-inner {
  display: flex; align-items: center; gap: 2rem;
  height: 100%;
}
.logo {
  display: flex; align-items: center; gap: .5rem;
  font-size: 1.25rem; font-weight: 700; color: var(--c-primary);
  text-decoration: none; flex-shrink: 0;
}
.logo-icon { font-size: 1.1rem; }

.nav-links {
  display: flex; gap: 1.5rem; align-items: center; flex: 1;
}
.nav-links a {
  color: var(--c-text-2); font-size: .95rem;
  text-decoration: none; transition: color .15s;
}
.nav-links a:hover,
.nav-links a.router-link-active { color: var(--c-primary); }

.nav-actions { display: flex; align-items: center; gap: .6rem; margin-left: auto; }
.nav-user { font-size: .9rem; color: var(--c-text-2); }

.burger {
  display: none; flex-direction: column; gap: 5px;
  background: none; border: none; cursor: pointer; padding: .3rem;
}
.burger span {
  display: block; width: 22px; height: 2px;
  background: var(--c-text); border-radius: 2px; transition: .2s;
}

@media (max-width: 768px) {
  .nav-links {
    display: none; position: absolute; top: var(--nav-h); left: 0; right: 0;
    background: var(--c-surface); flex-direction: column; padding: 1rem 1.5rem;
    border-bottom: 1px solid var(--c-border); box-shadow: var(--shadow-md);
    gap: .75rem;
  }
  .nav-links.open { display: flex; }
  .burger { display: flex; }
}
</style>
