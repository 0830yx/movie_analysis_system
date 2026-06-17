import { onMounted, onUnmounted, ref } from 'vue'

const FAB_POS_KEY = 'cineinsight_ai_fab_pos'
const PANEL_POS_KEY = 'cineinsight_ai_panel_pos'

const panelOpen = ref(false)
const fabPos = ref({ x: 0, y: 0 })
const panelPos = ref({ x: 0, y: 0 })
const positionsReady = ref(false)

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max)
}

function defaultFabPos() {
  const size = 56
  return {
    x: Math.max(16, window.innerWidth - size - 24),
    y: Math.max(16, window.innerHeight - size - 24),
  }
}

function defaultPanelPos() {
  const w = Math.min(400, window.innerWidth - 32)
  const h = Math.min(560, window.innerHeight - 120)
  return {
    x: Math.max(16, window.innerWidth - w - 24),
    y: Math.max(72, window.innerHeight - h - 88),
  }
}

function loadPos(key, fallback) {
  try {
    const raw = localStorage.getItem(key)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Number.isFinite(parsed.x) && Number.isFinite(parsed.y)) return parsed
    }
  } catch {
    /* ignore */
  }
  return fallback()
}

function savePos(key, pos) {
  localStorage.setItem(key, JSON.stringify({ x: Math.round(pos.x), y: Math.round(pos.y) }))
}

function initPositions() {
  fabPos.value = loadPos(FAB_POS_KEY, defaultFabPos)
  panelPos.value = loadPos(PANEL_POS_KEY, defaultPanelPos)
  positionsReady.value = true
}

function openPanel() {
  panelOpen.value = true
}

function closePanel() {
  panelOpen.value = false
}

function togglePanel() {
  panelOpen.value = !panelOpen.value
}

function useDrag(onMove, onEnd) {
  let dragging = false
  let startX = 0
  let startY = 0
  let originX = 0
  let originY = 0

  function onMouseMove(e) {
    if (!dragging) return
    onMove(originX + e.clientX - startX, originY + e.clientY - startY)
  }

  function onMouseUp() {
    if (!dragging) return
    dragging = false
    window.removeEventListener('mousemove', onMouseMove)
    window.removeEventListener('mouseup', onMouseUp)
    onEnd?.()
  }

  function start(e, current) {
    if (e.button !== 0) return
    dragging = true
    startX = e.clientX
    startY = e.clientY
    originX = current.x
    originY = current.y
    window.addEventListener('mousemove', onMouseMove)
    window.addEventListener('mouseup', onMouseUp)
  }

  return { start }
}

const fabDrag = useDrag(
  (x, y) => {
    const size = 56
    fabPos.value = {
      x: clamp(x, 8, window.innerWidth - size - 8),
      y: clamp(y, 8, window.innerHeight - size - 8),
    }
  },
  () => savePos(FAB_POS_KEY, fabPos.value),
)

const panelDrag = useDrag(
  (x, y) => {
    const w = Math.min(400, window.innerWidth - 32)
    const h = Math.min(560, window.innerHeight - 80)
    panelPos.value = {
      x: clamp(x, 8, window.innerWidth - w - 8),
      y: clamp(y, 8, window.innerHeight - h - 8),
    }
  },
  () => savePos(PANEL_POS_KEY, panelPos.value),
)

let resizeHandler = null

export function useAiFloat() {
  onMounted(() => {
    if (!positionsReady.value) initPositions()
    resizeHandler = () => {
      fabPos.value = {
        x: clamp(fabPos.value.x, 8, window.innerWidth - 64),
        y: clamp(fabPos.value.y, 8, window.innerHeight - 64),
      }
    }
    window.addEventListener('resize', resizeHandler)
  })

  onUnmounted(() => {
    if (resizeHandler) window.removeEventListener('resize', resizeHandler)
  })

  return {
    panelOpen,
    fabPos,
    panelPos,
    positionsReady,
    openPanel,
    closePanel,
    togglePanel,
    startFabDrag: (e) => fabDrag.start(e, fabPos.value),
    startPanelDrag: (e) => panelDrag.start(e, panelPos.value),
  }
}

// 供 NavBar 等无 onMounted 的组件使用
export function openAiPanel() {
  if (!positionsReady.value) initPositions()
  panelOpen.value = true
}

export function closeAiPanel() {
  panelOpen.value = false
}

export function toggleAiPanel() {
  if (!positionsReady.value) initPositions()
  panelOpen.value = !panelOpen.value
}

if (typeof window !== 'undefined') {
  initPositions()
}
