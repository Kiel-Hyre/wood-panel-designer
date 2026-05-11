import { defineStore } from 'pinia'
import { api } from '../lib/api.js'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    booted: false,
  }),
  actions: {
    async bootstrap() {
      const token = localStorage.getItem('token')
      if (!token) {
        this.booted = true
        return
      }
      try {
        const r = await api.get('/api/auth/me')
        this.user = r.data.user
      } catch (e) {
        localStorage.removeItem('token')
      } finally {
        this.booted = true
      }
    },
    async login(email, password) {
      const r = await api.post('/api/auth/login', { email, password })
      localStorage.setItem('token', r.data.token)
      this.user = r.data.user
    },
    async signup(email, password) {
      const r = await api.post('/api/auth/signup', { email, password })
      localStorage.setItem('token', r.data.token)
      this.user = r.data.user
    },
    logout() {
      localStorage.removeItem('token')
      this.user = null
    },
  },
})
