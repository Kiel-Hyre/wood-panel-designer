<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../lib/api.js'

const data = ref({})
const STATUSES = ['DRAFT', 'UPLOADED', 'ARRANGING', 'PROOFING', 'APPROVED', 'PRINTED', 'SHIPPED']

async function refresh() {
  const r = await api.get('/api/operator/pipeline')
  data.value = r.data.pipeline
}

async function markPrinted(id) { await api.post(`/api/operator/jobs/${id}/mark-printed`); refresh() }
async function markShipped(id) { await api.post(`/api/operator/jobs/${id}/mark-shipped`); refresh() }

onMounted(refresh)
</script>

<template>
  <div class="container">
    <h2>Operator pipeline</h2>
    <div class="card" style="margin-bottom: 12px; border-left: 4px solid var(--accent);">
      <strong>Pipeline guide.</strong> Each column is a job status.
      <span class="muted">DRAFT → UPLOADED → ARRANGING (customer working / submitted) → PROOFING (proof sent) → APPROVED → PRINTED → SHIPPED.</span>
      A yellow <span class="badge" style="background: #fde68a; color: #92400e;">submitted</span> badge means the customer has handed the job to you and is waiting. Click a job to open it, refine the layout, and send a proof.
    </div>
    <div class="row" style="align-items: flex-start; gap: 14px; overflow-x: auto;">
      <div v-for="s in STATUSES" :key="s" class="card" style="min-width: 260px;">
        <h3 style="margin-top: 0;">{{ s }} <span class="muted">({{ (data[s] || []).length }})</span></h3>
        <div v-for="j in (data[s] || [])" :key="j.id" style="border-top: 1px solid var(--border); padding: 8px 0;">
          <div>
            <router-link :to="`/jobs/${j.id}`"><strong>{{ j.title }}</strong></router-link>
            <span v-if="j.submitted_at" class="badge" style="background: #fde68a; color: #92400e; margin-left: 6px;">submitted</span>
          </div>
          <div class="muted" style="font-size: 12px;">#{{ j.id }} · {{ j.wall_width_mm }}×{{ j.wall_height_mm }}mm</div>
          <div v-if="j.submitted_at" class="muted" style="font-size: 11px;">submitted {{ new Date(j.submitted_at).toLocaleString() }}</div>
          <div class="row" style="margin-top: 4px;">
            <button v-if="s === 'APPROVED'" @click="markPrinted(j.id)">Mark printed</button>
            <button v-if="s === 'PRINTED'" @click="markShipped(j.id)">Mark shipped</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
