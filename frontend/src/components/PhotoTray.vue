<script setup>
import { ref } from 'vue'
import { api } from '../lib/api.js'

const props = defineProps({
  jobId: { type: [String, Number], required: true },
  photos: { type: Array, required: true },
  readonly: { type: Boolean, default: false },
})
const emit = defineEmits(['refresh', 'photo-dragstart'])

const dragOver = ref(false)
const uploading = ref([])

async function handleFiles(fileList) {
  const files = Array.from(fileList)
  for (const f of files) {
    const id = Math.random().toString(36).slice(2)
    const item = { id, filename: f.name, progress: 0, error: '' }
    uploading.value.push(item)
    try {
      const presign = await api.post(`/api/jobs/${props.jobId}/photos/presign`, {
        filename: f.name, content_type: f.type || 'image/jpeg',
      })
      const url = presign.data.url
      const photoId = presign.data.photo.id
      await new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest()
        xhr.open('PUT', url)
        xhr.setRequestHeader('Content-Type', f.type || 'image/jpeg')
        xhr.upload.onprogress = (e) => {
          if (e.lengthComputable) item.progress = Math.round((e.loaded / e.total) * 100)
        }
        xhr.onload = () => xhr.status >= 200 && xhr.status < 300 ? resolve() : reject(new Error('upload failed: ' + xhr.status))
        xhr.onerror = () => reject(new Error('network error'))
        xhr.send(f)
      })
      await api.post(`/api/jobs/${props.jobId}/photos/${photoId}/complete`)
      uploading.value = uploading.value.filter(u => u.id !== id)
      emit('refresh')
    } catch (e) {
      item.error = e.message
    }
  }
}

function onDrop(evt) {
  dragOver.value = false
  if (props.readonly) return
  if (evt.dataTransfer.files?.length) handleFiles(evt.dataTransfer.files)
}

const fileInput = ref(null)
function openPicker() { fileInput.value.click() }
function onPick(evt) { if (evt.target.files.length) handleFiles(evt.target.files) }

async function removePhoto(p) {
  if (!confirm('Remove this photo?')) return
  await api.delete(`/api/jobs/${props.jobId}/photos/${p.id}`)
  emit('refresh')
}

function onPhotoDragStart(evt, photo) {
  evt.dataTransfer.setData('application/x-panel-photo', String(photo.id))
  evt.dataTransfer.effectAllowed = 'copy'
  emit('photo-dragstart', photo)
}
</script>

<template>
  <div class="card" style="width: 240px; height: 100%;">
    <h3 style="margin-top: 0;">Photos</h3>
    <div v-if="!readonly"
         :class="['drop', dragOver ? 'over' : '']"
         @click="openPicker"
         @dragover.prevent="dragOver = true"
         @dragleave="dragOver = false"
         @drop.prevent="onDrop">
      Drag photos here or click to choose
      <input ref="fileInput" type="file" accept="image/jpeg,image/png,image/webp" multiple @change="onPick" style="display:none;" />
    </div>

    <div v-for="u in uploading" :key="u.id" class="muted" style="font-size: 11px; margin: 4px 0;">
      {{ u.filename }}: <span v-if="u.error" class="error">{{ u.error }}</span><span v-else>{{ u.progress }}%</span>
    </div>

    <div class="thumbs">
      <div v-for="p in photos" :key="p.id" class="thumb" :draggable="!readonly" @dragstart="(e) => onPhotoDragStart(e, p)">
        <img v-if="p.url" :src="p.url" />
        <div v-else class="thumb-empty">…</div>
        <div class="thumb-meta">
          <div class="muted" style="font-size: 10px; word-break: break-all;">{{ p.filename }}</div>
          <button v-if="!readonly" class="danger" style="padding: 2px 6px; font-size: 11px;" @click="removePhoto(p)">×</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.drop {
  border: 2px dashed var(--border);
  border-radius: 6px;
  padding: 14px 8px;
  text-align: center;
  color: var(--muted);
  cursor: pointer;
  font-size: 12px;
}
.drop.over { border-color: var(--accent); background: var(--accent-soft); }
.thumbs { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.thumb { width: 100%; border: 1px solid var(--border); border-radius: 4px; padding: 4px; }
.thumb img { width: 100%; height: 80px; object-fit: cover; border-radius: 3px; cursor: grab; }
.thumb-empty { width: 100%; height: 80px; background: #eee; border-radius: 3px; display: flex; align-items: center; justify-content: center; }
.thumb-meta { display: flex; gap: 4px; align-items: center; margin-top: 4px; }
</style>
