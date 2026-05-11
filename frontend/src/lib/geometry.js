// Mirror of backend geometry. All values in mm.
// Wall frame: +x right, +y down. Rotation is CLOCKWISE around panel CENTRE.

export function rotateCW({ x, y }, pivot, deg) {
  const t = (deg * Math.PI) / 180
  const c = Math.cos(t), s = Math.sin(t)
  const dx = x - pivot.x, dy = y - pivot.y
  return { x: pivot.x + c * dx - s * dy, y: pivot.y + s * dx + c * dy }
}

export function panelCentre(p) {
  return { x: p.x_mm + p.width_mm / 2, y: p.y_mm + p.height_mm / 2 }
}

export function localToWall(panel, local) {
  const pre = { x: panel.x_mm + local.x, y: panel.y_mm + local.y }
  if (!panel.rotation_deg) return pre
  return rotateCW(pre, panelCentre(panel), panel.rotation_deg)
}

export function panelCorners(panel) {
  const locals = [
    { x: 0, y: 0 },
    { x: panel.width_mm, y: 0 },
    { x: panel.width_mm, y: panel.height_mm },
    { x: 0, y: panel.height_mm },
  ]
  return locals.map((l) => localToWall(panel, l))
}

export function snapTo(value, step) {
  return Math.round(value / step) * step
}
