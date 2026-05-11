import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from './stores/auth.js'

import Home from './views/Home.vue'
import Login from './views/Login.vue'
import Signup from './views/Signup.vue'
import CustomerJobs from './views/CustomerJobs.vue'
import JobEditor from './views/JobEditor.vue'
import OperatorPipeline from './views/OperatorPipeline.vue'
import Catalog from './views/Catalog.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Home },
    { path: '/login', component: Login },
    { path: '/signup', component: Signup },
    { path: '/jobs', component: CustomerJobs, meta: { auth: true } },
    { path: '/jobs/:id', component: JobEditor, props: true, meta: { auth: true } },
    { path: '/operator', component: OperatorPipeline, meta: { auth: true, operator: true } },
    { path: '/catalog', component: Catalog, meta: { auth: true, operator: true } },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.auth && !auth.user) return { path: '/login', query: { next: to.fullPath } }
  if (to.meta.operator && auth.user && auth.user.role !== 'operator') return { path: '/' }
})

export default router
