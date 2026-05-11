<script setup>
import { useAuthStore } from './stores/auth.js'
import { useRouter } from 'vue-router'
const auth = useAuthStore()
const router = useRouter()

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="nav">
    <router-link to="/" class="brand">Panel Wall Designer</router-link>
    <template v-if="auth.user">
      <router-link v-if="auth.user.role === 'customer'" to="/jobs">My jobs</router-link>
      <router-link v-if="auth.user.role === 'operator'" to="/operator">Pipeline</router-link>
      <router-link v-if="auth.user.role === 'operator'" to="/catalog">Catalog</router-link>
    </template>
    <span class="spacer"></span>
    <template v-if="auth.user">
      <span class="muted">{{ auth.user.email }} <span class="badge">{{ auth.user.role }}</span></span>
      <button @click="logout">Sign out</button>
    </template>
    <template v-else>
      <router-link to="/login">Sign in</router-link>
      <router-link to="/signup">Sign up</router-link>
    </template>
  </div>
  <router-view />
</template>
