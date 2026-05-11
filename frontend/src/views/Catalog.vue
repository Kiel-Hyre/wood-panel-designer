<script setup>
import { ref, onMounted, computed } from 'vue'
import { api } from '../lib/api.js'
import HoleEditor from '../components/HoleEditor.vue'

const sizes = ref([])
const editing = ref(null)
const form = ref({ name: '', width_mm: 300, height_mm: 300, thickness_mm: 20, price_cents: 5000, active: true })
const error = ref('')

async function refresh() {
  const r = await api.get('/api/catalog')
  sizes.value = r.data.sizes
}

async function save() {
  error.value = ''
  try {
    if (editing.value && editing.value.id) {
      await api.patch(`/api/catalog/${editing.value.id}`, form.value)
    } else {
      await api.post('/api/catalog', form.value)
    }
    editing.value = null
    refresh()
  } catch (e) {
    error.value = e.response?.data?.error || 'save failed'
  }
}

function startNew() {
  editing.value = { id: null }
  form.value = { name: '', width_mm: 300, height_mm: 300, thickness_mm: 20, price_cents: 5000, active: true }
}

function startEdit(cs) {
  editing.value = cs
  form.value = { ...cs }
}

async function deactivate(cs) {
  if (!confirm('Deactivate this canvas size?')) return
  await api.delete(`/api/catalog/${cs.id}`)
  refresh()
}

async function saveHoles(size_id, holes) {
  await api.put(`/api/catalog/${size_id}/holes`, { holes })
  refresh()
}

onMounted(refresh)
</script>

<template>
  <div class="container">
    <div class="card" style="margin-bottom: 12px; border-left: 4px solid var(--accent);">
      <strong>Catalog guide.</strong> Each row is a physical wood-panel SKU. Customers can only place panels using sizes flagged <em>active</em>.
      Below the table, each size has a <strong>hole-position editor</strong> — click to add a drill point in mm relative to the panel&rsquo;s top-left, drag to reposition, or type exact coordinates.
      The 1:1 template PDF transforms these holes by the panel&rsquo;s rotation when drawing red ✕&rsquo;s. Sizes with no holes get a fallback (centred, 50 mm from top) and a <span class="warn">needs hole config</span> warning.
    </div>
    <div class="row">
      <h2 style="flex: 1;">Canvas catalog</h2>
      <button class="primary" @click="startNew" title="Add a new wood-panel SKU. Dimensions in mm, thickness, price, and active flag.">Add size</button>
    </div>

    <div v-if="editing" class="card" style="margin: 12px 0;">
      <h3 style="margin-top: 0;">{{ editing.id ? 'Edit size' : 'New size' }}</h3>
      <div class="row">
        <div class="field" style="flex: 2;"><label>Name</label><input v-model="form.name" /></div>
        <div class="field"><label>Width mm</label><input v-model.number="form.width_mm" type="number" /></div>
        <div class="field"><label>Height mm</label><input v-model.number="form.height_mm" type="number" /></div>
        <div class="field"><label>Thickness mm</label><input v-model.number="form.thickness_mm" type="number" /></div>
        <div class="field"><label>Price (cents)</label><input v-model.number="form.price_cents" type="number" /></div>
        <div class="field"><label>Active</label><input v-model="form.active" type="checkbox" /></div>
      </div>
      <div v-if="error" class="error">{{ error }}</div>
      <div class="row" style="margin-top: 8px;">
        <button class="primary" @click="save">Save</button>
        <button @click="editing = null">Cancel</button>
      </div>
    </div>

    <table class="table">
      <thead><tr><th>Name</th><th>Size (mm)</th><th>Thickness</th><th>Price</th><th>Active</th><th>Holes</th><th></th></tr></thead>
      <tbody>
        <tr v-for="cs in sizes" :key="cs.id">
          <td>{{ cs.name }}</td>
          <td>{{ cs.width_mm }} × {{ cs.height_mm }}</td>
          <td>{{ cs.thickness_mm }} mm</td>
          <td>${{ (cs.price_cents / 100).toFixed(2) }}</td>
          <td>{{ cs.active ? 'yes' : 'no' }}</td>
          <td>
            <span v-if="cs.holes.length">{{ cs.holes.length }} configured</span>
            <span v-else class="warn">needs hole config</span>
          </td>
          <td>
            <button @click="startEdit(cs)">Edit</button>
            <button class="danger" @click="deactivate(cs)" v-if="cs.active">Deactivate</button>
          </td>
        </tr>
      </tbody>
    </table>

    <div v-for="cs in sizes" :key="`he-${cs.id}`" class="card" style="margin: 14px 0;">
      <h3 style="margin-top: 0;">Holes — {{ cs.name }} ({{ cs.width_mm }} × {{ cs.height_mm }} mm)</h3>
      <HoleEditor :width_mm="cs.width_mm" :height_mm="cs.height_mm" :initial="cs.holes"
                  @save="(holes) => saveHoles(cs.id, holes)" />
    </div>
  </div>
</template>
