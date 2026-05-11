import axios from 'axios'

// Default to same-origin (frontend is served by the FastAPI backend).
// Set VITE_API_BASE at build time if the backend lives elsewhere.
const baseURL = import.meta.env.VITE_API_BASE || ''

export const api = axios.create({ baseURL })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response && err.response.status === 401) {
      localStorage.removeItem('token')
    }
    return Promise.reject(err)
  },
)
