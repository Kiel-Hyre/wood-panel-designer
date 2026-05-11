<script setup>
import { ref } from 'vue'
import { useAuthStore } from '../stores/auth.js'
import { useRouter, useRoute } from 'vue-router'

const email = ref('')
const password = ref('')
const error = ref('')
const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

async function submit() {
  error.value = ''
  try {
    await auth.login(email.value, password.value)
    router.push(route.query.next || (auth.user.role === 'operator' ? '/operator' : '/jobs'))
  } catch (e) {
    error.value = e.response?.data?.error || 'sign-in failed'
  }
}
</script>

<template>
  <div class="container" style="max-width: 420px;">
    <h2>Sign in</h2>
    <form @submit.prevent="submit" class="col">
      <div class="field"><label>Email</label><input v-model="email" type="email" required /></div>
      <div class="field"><label>Password</label><input v-model="password" type="password" required /></div>
      <div v-if="error" class="error">{{ error }}</div>
      <button class="primary" type="submit">Sign in</button>
    </form>
    <p class="muted" style="margin-top: 8px;">
      No account yet? <router-link to="/signup">Sign up</router-link>
    </p>
  </div>
</template>
