<script setup>
import { ref } from 'vue'
import { useAuthStore } from '../stores/auth.js'
import { useRouter } from 'vue-router'

const email = ref('')
const password = ref('')
const error = ref('')
const auth = useAuthStore()
const router = useRouter()

async function submit() {
  error.value = ''
  try {
    await auth.signup(email.value, password.value)
    router.push('/jobs')
  } catch (e) {
    error.value = e.response?.data?.error || 'sign-up failed'
  }
}
</script>

<template>
  <div class="container" style="max-width: 420px;">
    <h2>Create an account</h2>
    <form @submit.prevent="submit" class="col">
      <div class="field"><label>Email</label><input v-model="email" type="email" required /></div>
      <div class="field"><label>Password (8+ characters)</label><input v-model="password" type="password" required minlength="8" /></div>
      <div v-if="error" class="error">{{ error }}</div>
      <button class="primary" type="submit">Sign up</button>
    </form>
  </div>
</template>
