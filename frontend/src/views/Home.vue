<script setup>
import { useAuthStore } from '../stores/auth.js'
const auth = useAuthStore()
</script>

<template>
  <div class="container">
    <h1>Panel Wall Designer</h1>
    <p>Upload photos, arrange them on a virtual wall, and get a 1:1 hanging template that prints at actual size.</p>
    <div v-if="!auth.user" class="row" style="margin-top: 16px;">
      <router-link to="/signup"><button class="primary">Sign up</button></router-link>
      <router-link to="/login"><button>Sign in</button></router-link>
    </div>
    <div v-else class="row" style="margin-top: 16px;">
      <router-link v-if="auth.user.role === 'customer'" to="/jobs"><button class="primary">Go to my jobs</button></router-link>
      <router-link v-if="auth.user.role === 'operator'" to="/operator"><button class="primary">Open pipeline</button></router-link>
    </div>
  </div>
</template>
