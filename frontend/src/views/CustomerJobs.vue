<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../lib/api.js'
import { useRouter } from 'vue-router'

const jobs = ref([])
const showNew = ref(false)
const showHelp = ref(true)
const title = ref('')
const wallW = ref(2000)
const wallH = ref(1500)
const error = ref('')
const seeding = ref(false)
const router = useRouter()

async function refresh() {
  const r = await api.get('/api/jobs')
  jobs.value = r.data.jobs
}

async function create() {
  error.value = ''
  try {
    const r = await api.post('/api/jobs', {
      title: title.value,
      wall_width_mm: wallW.value,
      wall_height_mm: wallH.value,
    })
    router.push(`/jobs/${r.data.job.id}`)
  } catch (e) {
    error.value = e.response?.data?.error || 'could not create job'
  }
}

async function seedDemo() {
  error.value = ''
  seeding.value = true
  try {
    const r = await api.post('/api/demo/seed')
    router.push(`/jobs/${r.data.job.id}`)
  } catch (e) {
    error.value = e.response?.data?.error || 'could not create demo'
  } finally {
    seeding.value = false
  }
}

onMounted(refresh)
</script>

<template>
  <div class="container">
    <div v-if="showHelp" class="card" style="margin-bottom: 14px; border-left: 4px solid var(--accent);">
      <div class="row" style="align-items: flex-start;">
        <div style="flex: 1;">
          <strong>How this works</strong>
          <ol style="margin: 6px 0 0 18px; padding: 0; line-height: 1.5;">
            <li><strong>Create a job</strong> with the wall width and height in mm — or click <em>Load demo</em> to skip ahead with placeholder photos already arranged.</li>
            <li><strong>Upload photos</strong> in the side tray and <strong>drag them onto the wall</strong>. Drop a photo on an existing panel to swap. Drag a panel to move (snaps to 10 mm). Rotate from the toolbar.</li>
            <li><strong>Submit for review</strong>. We&rsquo;ll send back a proof PDF; the editor locks until we get back to you.</li>
            <li><strong>Approve the proof</strong>, then <strong>download the 1:1 template PDF</strong> (or the compact version), tape it to your wall, and drill through the red ✕&rsquo;s.</li>
          </ol>
        </div>
        <button @click="showHelp = false" title="Hide this help banner">×</button>
      </div>
    </div>

    <div class="row">
      <h2 style="flex: 1;">My jobs</h2>
      <button @click="seedDemo" :disabled="seeding" title="Creates a ready-made job with four placeholder photos arranged on a 2000×1500 mm wall, so you can demo the whole flow without uploading.">
        {{ seeding ? 'Loading demo…' : 'Load demo' }}
      </button>
      <button class="primary" @click="showNew = !showNew" title="Start a blank job — you specify the wall size and upload your own photos.">New job</button>
    </div>

    <div v-if="showNew" class="card" style="margin-bottom: 16px;">
      <form @submit.prevent="create" class="col">
        <div class="field"><label>Title</label><input v-model="title" required /></div>
        <div class="row">
          <div class="field"><label>Wall width (mm)</label><input v-model.number="wallW" type="number" min="200" max="20000" required /></div>
          <div class="field"><label>Wall height (mm)</label><input v-model.number="wallH" type="number" min="200" max="20000" required /></div>
        </div>
        <div v-if="error" class="error">{{ error }}</div>
        <div class="row">
          <button class="primary" type="submit">Create</button>
          <button type="button" @click="showNew = false">Cancel</button>
        </div>
      </form>
    </div>

    <div v-if="!jobs.length" class="muted">No jobs yet. Create one to get started.</div>
    <table v-else class="table">
      <thead><tr><th>Title</th><th>Wall</th><th>Status</th><th>Updated</th><th></th></tr></thead>
      <tbody>
        <tr v-for="j in jobs" :key="j.id">
          <td>{{ j.title }}</td>
          <td>{{ j.wall_width_mm }} × {{ j.wall_height_mm }} mm</td>
          <td><span class="badge">{{ j.status }}</span></td>
          <td>{{ new Date(j.updated_at).toLocaleString() }}</td>
          <td><router-link :to="`/jobs/${j.id}`">Open</router-link></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
