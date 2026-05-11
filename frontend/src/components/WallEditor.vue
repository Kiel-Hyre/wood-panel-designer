<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { panelCorners, snapTo } from '../lib/geometry.js'

const props = defineProps({
  wallWidth: { type: Number, required: true },   // mm
  wallHeight: { type: Number, required: true },   // mm
  panels: { type: Array, required: true },        // [{id?, canvas_size_id, photo_id, x_mm, y_mm, rotation_deg, z, label, width_mm, height_mm}]
  catalog: { type: Array, required: true },       // [{id, name, width_mm, height_mm, holes}]
  photos: { type: Array, required: true },        // [{id, url, filename}]
  readonly: { type: Boolean, default: false },
})
const emit = defineEmits(['update:panels'])

const SNAP_MM = 10

// Scale to fit container
const containerEl = ref(null)
const containerSize = ref({ w: 800, h: 600 })
function measureContainer() {
  if (!containerEl.value) return
  const r = containerEl.value.getBoundingClientRect()
  containerSize.value = { w: r.width, h: r.height }
}
const scale = computed(() => {
  const padding = 40
  const sx = (containerSize.value.w - padding) / props.wallWidth
  const sy = (containerSize.value.h - padding) / props.wallHeight
  return Math.min(sx, sy)
})

onMounted(() => {
  measureContainer()
  window.addEventListener('resize', measureContainer)
})
onBeforeUnmount(() => window.removeEventListener('resize', measureContainer))

const selectedIdx = ref(null)

// ---- undo / redo ----
const history = ref([])
const future = ref([])
const MAX_HISTORY = 20
function snapshot() {
  return JSON.parse(JSON.stringify(props.panels))
}
function pushHistory() {
  history.value.push(snapshot())
  if (history.value.length > MAX_HISTORY) history.value.shift()
  future.value = []
}
function undo() {
  if (!history.value.length) return
  future.value.push(snapshot())
  emit('update:panels', history.value.pop())
}
function redo() {
  if (!future.value.length) return
  history.value.push(snapshot())
  emit('update:panels', future.value.pop())
}

function mutate(fn) {
  if (props.readonly) return
  pushHistory()
  const next = snapshot()
  fn(next)
  emit('update:panels', next)
}

// ---- drag a photo onto the wall -> create a panel ----
function onWallDragOver(evt) {
  if (props.readonly) return
  if (evt.dataTransfer.types.includes('application/x-panel-photo') ||
      evt.dataTransfer.types.includes('application/x-panel-resize')) {
    evt.preventDefault()
    evt.dataTransfer.dropEffect = 'copy'
  }
}
function onWallDrop(evt) {
  if (props.readonly) return
  const photoId = evt.dataTransfer.getData('application/x-panel-photo')
  const resizeId = evt.dataTransfer.getData('application/x-panel-resize')
  const rect = wallSvg.value.getBoundingClientRect()
  const mx = (evt.clientX - rect.left) / scale.value
  const my = (evt.clientY - rect.top) / scale.value
  if (photoId) {
    const ph = props.photos.find(p => String(p.id) === photoId)
    if (!ph) return
    // Drop existing panel target? check if dropping on a panel: replace photo on that panel
    const targetIdx = panelAtPoint(mx, my)
    if (targetIdx !== null) {
      mutate(arr => { arr[targetIdx].photo_id = ph.id })
      return
    }
    // Otherwise create a new panel with the default catalog size (smallest active).
    const cs = props.catalog[0]
    if (!cs) { alert('No active canvas sizes in catalog.'); return }
    const cx = snapTo(mx - cs.width_mm / 2, SNAP_MM)
    const cy = snapTo(my - cs.height_mm / 2, SNAP_MM)
    mutate(arr => {
      arr.push({
        canvas_size_id: cs.id,
        photo_id: ph.id,
        x_mm: cx, y_mm: cy, rotation_deg: 0,
        z: arr.length, label: `P${arr.length + 1}`,
        width_mm: cs.width_mm, height_mm: cs.height_mm,
      })
    })
  }
}

function panelAtPoint(mx, my) {
  for (let i = props.panels.length - 1; i >= 0; i--) {
    const p = props.panels[i]
    const corners = panelCorners(p)
    if (pointInPolygon({ x: mx, y: my }, corners)) return i
  }
  return null
}
function pointInPolygon(pt, poly) {
  let inside = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i].x, yi = poly[i].y
    const xj = poly[j].x, yj = poly[j].y
    const intersect = ((yi > pt.y) !== (yj > pt.y)) &&
      (pt.x < (xj - xi) * (pt.y - yi) / ((yj - yi) || 1e-9) + xi)
    if (intersect) inside = !inside
  }
  return inside
}

// ---- pan a panel ----
const wallSvg = ref(null)
let dragState = null
function startPanelDrag(evt, i) {
  if (props.readonly) return
  evt.stopPropagation()
  selectedIdx.value = i
  const rect = wallSvg.value.getBoundingClientRect()
  const mx = (evt.clientX - rect.left) / scale.value
  const my = (evt.clientY - rect.top) / scale.value
  pushHistory()
  dragState = { i, ox: mx - props.panels[i].x_mm, oy: my - props.panels[i].y_mm }
  window.addEventListener('mousemove', onPanelDrag)
  window.addEventListener('mouseup', endPanelDrag)
}
function onPanelDrag(evt) {
  if (!dragState) return
  const rect = wallSvg.value.getBoundingClientRect()
  const mx = (evt.clientX - rect.left) / scale.value
  const my = (evt.clientY - rect.top) / scale.value
  const next = snapshot()
  next[dragState.i].x_mm = snapTo(mx - dragState.ox, SNAP_MM)
  next[dragState.i].y_mm = snapTo(my - dragState.oy, SNAP_MM)
  emit('update:panels', next)
}
function endPanelDrag() {
  dragState = null
  window.removeEventListener('mousemove', onPanelDrag)
  window.removeEventListener('mouseup', endPanelDrag)
}

// ---- rotate / resize / remove ----
function rotate(i, delta) {
  mutate(arr => { arr[i].rotation_deg = (arr[i].rotation_deg + delta) % 360 })
}
function setRotation(i, deg) {
  mutate(arr => { arr[i].rotation_deg = Number(deg) })
}
function changeSize(i, csId) {
  const cs = props.catalog.find(c => c.id === Number(csId))
  if (!cs) return
  mutate(arr => {
    arr[i].canvas_size_id = cs.id
    arr[i].width_mm = cs.width_mm
    arr[i].height_mm = cs.height_mm
  })
}
function removePanel(i) {
  mutate(arr => { arr.splice(i, 1) })
  selectedIdx.value = null
}

// ---- keyboard ----
function onKey(evt) {
  if (props.readonly) return
  const meta = evt.ctrlKey || evt.metaKey
  if (meta && evt.key === 'z' && !evt.shiftKey) { evt.preventDefault(); undo() }
  else if (meta && (evt.key === 'y' || (evt.key === 'z' && evt.shiftKey))) { evt.preventDefault(); redo() }
  else if ((evt.key === 'Delete' || evt.key === 'Backspace') && selectedIdx.value !== null) {
    evt.preventDefault(); removePanel(selectedIdx.value)
  }
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

// expose
defineExpose({ undo, redo })

// ---- panel rendering: rotation as SVG transform around centre ----
function panelTransform(p) {
  const cx = p.x_mm + p.width_mm / 2
  const cy = p.y_mm + p.height_mm / 2
  return `rotate(${p.rotation_deg || 0} ${cx} ${cy})`
}

function selectedPanel() {
  return selectedIdx.value !== null ? props.panels[selectedIdx.value] : null
}
</script>

<template>
  <div class="wall-wrap">
    <div class="wall-toolbar card" v-if="!readonly">
      <div class="row">
        <button @click="undo" :disabled="!history.length">Undo</button>
        <button @click="redo" :disabled="!future.length">Redo</button>
        <span class="muted">Snap 10 mm. Drag photo onto wall to add a panel. Drop a photo onto a panel to swap.</span>
      </div>
      <div v-if="selectedPanel()" class="row" style="margin-top: 8px; gap: 14px;">
        <strong>{{ selectedPanel().label || ('Panel ' + (selectedIdx + 1)) }}</strong>
        <div class="field">
          <label>Size</label>
          <select :value="selectedPanel().canvas_size_id" @change="changeSize(selectedIdx, $event.target.value)">
            <option v-for="cs in catalog" :key="cs.id" :value="cs.id">{{ cs.name }} ({{ cs.width_mm }}×{{ cs.height_mm }})</option>
          </select>
        </div>
        <div class="field">
          <label>Rotation (deg)</label>
          <input type="number" :value="selectedPanel().rotation_deg" @change="setRotation(selectedIdx, $event.target.value)" />
        </div>
        <button @click="rotate(selectedIdx, -90)">↺ -90°</button>
        <button @click="rotate(selectedIdx, 90)">↻ +90°</button>
        <button class="danger" @click="removePanel(selectedIdx)">Remove</button>
      </div>
    </div>

    <div ref="containerEl" class="wall-container">
      <svg ref="wallSvg"
           :width="wallWidth * scale" :height="wallHeight * scale"
           :viewBox="`0 0 ${wallWidth} ${wallHeight}`"
           preserveAspectRatio="xMinYMin meet"
           @dragover="onWallDragOver" @drop="onWallDrop"
           @mousedown="selectedIdx = null"
           style="background: white; border: 1px solid var(--border); box-shadow: var(--shadow);">
        <!-- 10mm minor / 100mm major grid -->
        <g>
          <line v-for="x in Math.floor(wallWidth / 100) + 1" :key="`vx-${x}`"
                :x1="(x - 1) * 100" :y1="0" :x2="(x - 1) * 100" :y2="wallHeight"
                stroke="#e0e4ea" stroke-width="0.5" vector-effect="non-scaling-stroke" />
          <line v-for="y in Math.floor(wallHeight / 100) + 1" :key="`hy-${y}`"
                :x1="0" :y1="(y - 1) * 100" :x2="wallWidth" :y2="(y - 1) * 100"
                stroke="#e0e4ea" stroke-width="0.5" vector-effect="non-scaling-stroke" />
        </g>
        <!-- rulers (every 200mm labelled) -->
        <g>
          <text v-for="x in Math.floor(wallWidth / 200) + 1" :key="`xl-${x}`"
                :x="(x - 1) * 200" :y="-3" font-size="14" fill="#888" text-anchor="middle">{{ (x - 1) * 200 }}</text>
          <text v-for="y in Math.floor(wallHeight / 200) + 1" :key="`yl-${y}`"
                :x="-4" :y="(y - 1) * 200 + 5" font-size="14" fill="#888" text-anchor="end">{{ (y - 1) * 200 }}</text>
        </g>
        <!-- wall outline -->
        <rect x="0" y="0" :width="wallWidth" :height="wallHeight" fill="none" stroke="#1f4e8a" stroke-width="2" vector-effect="non-scaling-stroke" />
        <!-- panels -->
        <g v-for="(p, i) in panels" :key="i" :transform="panelTransform(p)">
          <g @mousedown="(e) => startPanelDrag(e, i)">
            <image v-if="photos.find(ph => ph.id === p.photo_id)"
                   :href="photos.find(ph => ph.id === p.photo_id).url"
                   :x="p.x_mm" :y="p.y_mm" :width="p.width_mm" :height="p.height_mm"
                   preserveAspectRatio="xMidYMid slice" style="cursor: move;" />
            <rect v-else :x="p.x_mm" :y="p.y_mm" :width="p.width_mm" :height="p.height_mm"
                  fill="#fff" stroke="#888" stroke-dasharray="4 4" style="cursor: move;" />
            <rect :x="p.x_mm" :y="p.y_mm" :width="p.width_mm" :height="p.height_mm"
                  fill="none" :stroke="i === selectedIdx ? '#1f4e8a' : '#333'" :stroke-width="i === selectedIdx ? 3 : 1"
                  vector-effect="non-scaling-stroke" />
            <text :x="p.x_mm + 6" :y="p.y_mm + 18" font-size="14" fill="#1f4e8a">{{ p.label || ('P' + (i + 1)) }}</text>
          </g>
        </g>
      </svg>
    </div>
  </div>
</template>

<style scoped>
.wall-wrap { display: flex; flex-direction: column; gap: 8px; height: 100%; }
.wall-toolbar { padding: 8px 12px; }
.wall-container { flex: 1; min-height: 400px; padding: 30px; background: var(--bg); overflow: auto; }
</style>
