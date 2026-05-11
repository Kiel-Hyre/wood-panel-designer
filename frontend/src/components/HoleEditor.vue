<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  width_mm: { type: Number, required: true },
  height_mm: { type: Number, required: true },
  initial: { type: Array, default: () => [] },
})
const emit = defineEmits(['save'])

const holes = ref(props.initial.map(h => ({ ...h })))
watch(() => props.initial, (v) => { holes.value = v.map(h => ({ ...h })) })

// fixed-width display, scale chosen to fit
const DISPLAY_W = 600
const scale = computed(() => DISPLAY_W / props.width_mm)
const displayH = computed(() => props.height_mm * scale.value)

const svgEl = ref(null)
function svgToMM(evt) {
  const rect = svgEl.value.getBoundingClientRect()
  const x = (evt.clientX - rect.left) / scale.value
  const y = (evt.clientY - rect.top) / scale.value
  return { x, y }
}

function addHole(evt) {
  const { x, y } = svgToMM(evt)
  if (x < 0 || y < 0 || x > props.width_mm || y > props.height_mm) return
  holes.value.push({ label: `hole ${holes.value.length + 1}`, x_mm: Math.round(x * 10) / 10, y_mm: Math.round(y * 10) / 10 })
}

let dragIndex = null
function startDrag(idx, evt) {
  evt.stopPropagation()
  dragIndex = idx
  window.addEventListener('mousemove', moveDrag)
  window.addEventListener('mouseup', endDrag)
}
function moveDrag(evt) {
  if (dragIndex === null) return
  const rect = svgEl.value.getBoundingClientRect()
  const x = Math.max(0, Math.min(props.width_mm, (evt.clientX - rect.left) / scale.value))
  const y = Math.max(0, Math.min(props.height_mm, (evt.clientY - rect.top) / scale.value))
  holes.value[dragIndex].x_mm = Math.round(x * 10) / 10
  holes.value[dragIndex].y_mm = Math.round(y * 10) / 10
}
function endDrag() {
  dragIndex = null
  window.removeEventListener('mousemove', moveDrag)
  window.removeEventListener('mouseup', endDrag)
}

function remove(i) { holes.value.splice(i, 1) }
function save() { emit('save', holes.value.map(h => ({ label: h.label, x_mm: h.x_mm, y_mm: h.y_mm }))) }

// rulers every 50mm major, 10mm minor
const xTicks = computed(() => {
  const out = []
  for (let x = 0; x <= props.width_mm; x += 10) out.push({ x, major: x % 50 === 0 })
  return out
})
const yTicks = computed(() => {
  const out = []
  for (let y = 0; y <= props.height_mm; y += 10) out.push({ y, major: y % 50 === 0 })
  return out
})
</script>

<template>
  <div class="muted" style="margin-bottom: 6px;">Click to add a hole. Drag to move. Edit coordinates for fine adjustment.</div>
  <div style="overflow-x: auto;">
    <svg ref="svgEl" :width="DISPLAY_W" :height="displayH" :viewBox="`0 0 ${width_mm} ${height_mm}`"
         preserveAspectRatio="xMinYMin meet"
         @click="addHole"
         style="background: white; border: 1px solid var(--border); cursor: crosshair;">
      <rect x="0" y="0" :width="width_mm" :height="height_mm" fill="white" stroke="#1f4e8a" stroke-width="2" vector-effect="non-scaling-stroke" />
      <!-- ticks -->
      <g v-for="t in xTicks" :key="`xt-${t.x}`">
        <line :x1="t.x" :y1="0" :x2="t.x" :y2="t.major ? 8 : 4" stroke="#888" stroke-width="0.5" vector-effect="non-scaling-stroke" />
        <text v-if="t.major" :x="t.x" :y="-2" font-size="8" text-anchor="middle">{{ t.x }}</text>
      </g>
      <g v-for="t in yTicks" :key="`yt-${t.y}`">
        <line :x1="0" :y1="t.y" :x2="t.major ? 8 : 4" :y2="t.y" stroke="#888" stroke-width="0.5" vector-effect="non-scaling-stroke" />
        <text v-if="t.major" :x="-3" :y="t.y + 3" font-size="8" text-anchor="end">{{ t.y }}</text>
      </g>
      <g v-for="(h, i) in holes" :key="`h-${i}`" @mousedown="(e) => startDrag(i, e)" style="cursor: grab;">
        <circle :cx="h.x_mm" :cy="h.y_mm" r="6" fill="#b91c1c" />
        <text :x="h.x_mm + 8" :y="h.y_mm + 3" font-size="9" fill="#b91c1c">{{ h.label }}</text>
      </g>
    </svg>
  </div>
  <table class="table" style="margin-top: 8px;">
    <thead><tr><th>Label</th><th>x mm</th><th>y mm</th><th></th></tr></thead>
    <tbody>
      <tr v-for="(h, i) in holes" :key="i">
        <td><input v-model="h.label" /></td>
        <td><input v-model.number="h.x_mm" type="number" step="0.1" :max="width_mm" /></td>
        <td><input v-model.number="h.y_mm" type="number" step="0.1" :max="height_mm" /></td>
        <td><button class="danger" @click="remove(i)">Remove</button></td>
      </tr>
    </tbody>
  </table>
  <button class="primary" @click="save">Save holes</button>
</template>
