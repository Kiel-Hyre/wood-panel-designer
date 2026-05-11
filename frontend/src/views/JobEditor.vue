<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { api } from '../lib/api.js'
import { useAuthStore } from '../stores/auth.js'
import PhotoTray from '../components/PhotoTray.vue'
import WallEditor from '../components/WallEditor.vue'

const props = defineProps({ id: { type: [String, Number], required: true } })
const auth = useAuthStore()

const job = ref(null)
const photos = ref([])
const panels = ref([])
const catalog = ref([])
const error = ref('')
const saving = ref(false)
const savedAt = ref(null)

const isOperator = computed(() => auth.user?.role === 'operator')
const isReadonly = computed(() => {
  if (!job.value) return true
  if (isOperator.value) return ['APPROVED', 'PRINTED', 'SHIPPED'].includes(job.value.status)
  // customer: locked while submitted_at is set, during PROOFING, and after approval.
  if (job.value.submitted_at) return true
  return ['PROOFING', 'APPROVED', 'PRINTED', 'SHIPPED'].includes(job.value.status)
})
const isSubmitted = computed(() => !!(job.value && job.value.submitted_at))

async function load() {
  const [j, ph, lay, cat] = await Promise.all([
    api.get(`/api/jobs/${props.id}`),
    api.get(`/api/jobs/${props.id}/photos`),
    api.get(`/api/jobs/${props.id}/layout`),
    api.get('/api/catalog'),
  ])
  job.value = j.data.job
  photos.value = ph.data.photos
  panels.value = lay.data.panels.map(p => ({ ...p }))
  catalog.value = cat.data.sizes
}

let saveTimer = null
function schedulePanelSave() {
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(async () => {
    saving.value = true
    try {
      const body = {
        panels: panels.value.map(p => ({
          canvas_size_id: p.canvas_size_id,
          photo_id: p.photo_id,
          x_mm: p.x_mm, y_mm: p.y_mm,
          rotation_deg: p.rotation_deg,
          z: p.z, label: p.label,
        })),
      }
      const r = await api.put(`/api/jobs/${props.id}/layout`, body)
      panels.value = r.data.panels.map(p => ({ ...p }))
      if (job.value) job.value.status = r.data.status
      savedAt.value = new Date()
    } catch (e) {
      error.value = e.response?.data?.error || 'autosave failed'
    } finally {
      saving.value = false
    }
  }, 400)
}

function onPanelsUpdate(next) {
  panels.value = next
  schedulePanelSave()
}

async function refreshPhotos() {
  const r = await api.get(`/api/jobs/${props.id}/photos`)
  photos.value = r.data.photos
}

async function submitForReview() {
  error.value = ''
  if (!confirm('Submit this job for our team to review? Your layout will lock until we get back to you.')) return
  try {
    const r = await api.post(`/api/jobs/${props.id}/submit`)
    job.value = r.data.job
  } catch (e) {
    error.value = e.response?.data?.error || 'could not submit'
  }
}

async function sendProof() {
  const r = await api.post(`/api/jobs/${props.id}/proof/send`)
  job.value = r.data.job
}

async function approve() {
  if (!confirm('Approve this proof? Layout will be locked.')) return
  const r = await api.post(`/api/jobs/${props.id}/approve`)
  job.value = r.data.job
}

async function requestChanges() {
  const r = await api.post(`/api/jobs/${props.id}/request-changes`)
  job.value = r.data.job
}

async function backToArranging() {
  const r = await api.post(`/api/operator/jobs/${props.id}/back-to-arranging`)
  job.value = r.data.job
}

async function markPrinted() {
  const r = await api.post(`/api/operator/jobs/${props.id}/mark-printed`)
  job.value = r.data.job
}

async function markShipped() {
  const r = await api.post(`/api/operator/jobs/${props.id}/mark-shipped`)
  job.value = r.data.job
}

function downloadAuth(path, filename) {
  // Backend requires Authorization; use fetch + blob to download.
  const token = localStorage.getItem('token')
  return fetch(`${api.defaults.baseURL}${path}`, { headers: { Authorization: `Bearer ${token}` } })
    .then(r => { if (!r.ok) throw new Error('download failed'); return r.blob() })
    .then(blob => {
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = filename; a.click()
      URL.revokeObjectURL(url)
    })
    .catch(e => alert(e.message))
}

onMounted(load)
</script>

<template>
  <div v-if="!job" class="container">Loading…</div>
  <div v-else class="container" style="max-width: 1500px;">
    <div class="row">
      <div style="flex: 1;">
        <h2 style="margin: 0;">{{ job.title }}</h2>
        <div class="muted">{{ job.wall_width_mm }} × {{ job.wall_height_mm }} mm · <span class="badge">{{ job.status }}</span></div>
      </div>
      <div class="row">
        <span v-if="saving" class="muted">saving…</span>
        <span v-else-if="savedAt" class="muted">saved {{ savedAt.toLocaleTimeString() }}</span>
      </div>
    </div>

    <div v-if="!isOperator && isSubmitted && job.status !== 'PROOFING'" class="card" style="margin: 10px 0; border-left: 4px solid var(--accent); color: var(--accent);">
      <strong>Submitted for review.</strong> We&rsquo;ll review your layout and send you a proof. The editor is locked until we get back to you.
    </div>
    <div v-else-if="isReadonly" class="card warn" style="margin: 10px 0; color: var(--warn);">
      The layout is read-only in this state.
    </div>

    <!-- Action bar -->
    <div class="card" style="margin: 10px 0;">
      <div class="row" style="flex-wrap: wrap; gap: 8px;">
        <!-- customer actions -->
        <template v-if="!isOperator">
          <button v-if="['DRAFT','UPLOADED','ARRANGING'].includes(job.status) && !isSubmitted" class="primary" @click="submitForReview"
                  title="Send this job to our team. Your editor will lock until we send back a proof.">Submit for review</button>
          <template v-if="job.status === 'PROOFING'">
            <button class="primary" @click="approve"
                    title="Approve the proof. Layout locks and moves to production. You'll be able to download the 1:1 hanging template.">Approve</button>
            <button @click="requestChanges"
                    title="Reject the proof and reopen the editor so you can adjust the layout.">Request changes</button>
          </template>
        </template>
        <!-- operator actions -->
        <template v-if="isOperator">
          <button v-if="job.status === 'ARRANGING'" class="primary" @click="sendProof"
                  title="Send a proof to the customer. Job moves to PROOFING; customer can Approve or Request changes.">Send proof to customer</button>
          <button v-if="job.status === 'PROOFING' || (job.status === 'ARRANGING' && isSubmitted)" @click="backToArranging"
                  title="Reopen the layout for the customer (or for further refinement). Clears the submitted state.">Send back to customer</button>
          <button v-if="job.status === 'APPROVED'" class="primary" @click="markPrinted"
                  title="Mark the panels as printed in the shop. Moves status to PRINTED.">Mark printed</button>
          <button v-if="job.status === 'PRINTED'" class="primary" @click="markShipped"
                  title="Mark the order as shipped to the customer. Final status.">Mark shipped</button>
          <button v-if="['APPROVED','PRINTED','SHIPPED'].includes(job.status)" @click="downloadAuth(`/api/jobs/${id}/print-master.zip`, `job-${id}-print-master.zip`)"
                  title="Zip of per-panel JPEGs at 300 dpi, sized exactly to each catalog panel, plus a MANIFEST.txt. This is what the print shop uses.">Download print master (zip)</button>
        </template>
        <!-- shared download buttons -->
        <button @click="downloadAuth(`/api/jobs/${id}/template.pdf`, `job-${id}-template-1to1.pdf`)" title="All tiles, including blanks; tape every page together onto the wall.">Download 1:1 template PDF (full)</button>
        <button @click="downloadAuth(`/api/jobs/${id}/template.pdf?skip_empty=1`, `job-${id}-template-1to1-compact.pdf`)" title="Only tiles with drill marks or panel outlines. Each tile's wall-coord origin is in the footer.">Download 1:1 template PDF (compact)</button>
        <button @click="downloadAuth(`/api/jobs/${id}/reference.pdf`, `job-${id}-reference.pdf`)" title="Single-page bird's-eye view of the layout with drill positions in a table.">Download reference PDF</button>
      </div>
      <div v-if="error" class="error" style="margin-top: 8px;">{{ error }}</div>
    </div>

    <div class="editor-grid">
      <PhotoTray :jobId="id" :photos="photos" :readonly="isReadonly" @refresh="refreshPhotos" />
      <WallEditor
        :wallWidth="job.wall_width_mm"
        :wallHeight="job.wall_height_mm"
        :panels="panels"
        :catalog="catalog.filter(c => c.active !== false)"
        :photos="photos"
        :readonly="isReadonly"
        @update:panels="onPanelsUpdate"
      />
    </div>
  </div>
</template>

<style scoped>
.editor-grid {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 12px;
  height: calc(100vh - 240px);
  min-height: 500px;
}
</style>
