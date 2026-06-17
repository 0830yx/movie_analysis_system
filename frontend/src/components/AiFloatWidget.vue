<script setup>
import { onMounted, ref } from 'vue'
import ChatPanelContent from './ChatPanelContent.vue'
import { initChatAssistant } from '../composables/useChatAssistant.js'
import { useAiFloat } from '../composables/useAiFloat.js'

const {
  panelOpen,
  fabPos,
  panelPos,
  positionsReady,
  closePanel,
  startFabDrag,
  startPanelDrag,
} = useAiFloat()

const fabMoved = ref(false)
const dragStart = ref({ x: 0, y: 0 })

onMounted(() => {
  initChatAssistant()
})

function onFabMouseDown(e) {
  fabMoved.value = false
  dragStart.value = { x: e.clientX, y: e.clientY }
  const onMove = (ev) => {
    const dx = ev.clientX - dragStart.value.x
    const dy = ev.clientY - dragStart.value.y
    if (Math.abs(dx) + Math.abs(dy) > 4) fabMoved.value = true
  }
  const onUp = () => {
    window.removeEventListener('mousemove', onMove)
    window.removeEventListener('mouseup', onUp)
    if (!fabMoved.value) {
      panelOpen.value = !panelOpen.value
    }
  }
  window.addEventListener('mousemove', onMove)
  window.addEventListener('mouseup', onUp)
  startFabDrag(e)
}

function minimizePanel() {
  closePanel()
}
</script>

<template>
  <Teleport to="body">
    <div v-if="positionsReady" class="ai-float-root" aria-live="polite">
      <Transition name="panel-slide">
        <div
          v-show="panelOpen"
          class="ai-panel surface-card"
          :style="{ left: `${panelPos.x}px`, top: `${panelPos.y}px` }"
          role="dialog"
          aria-label="AI 电影助手"
        >
          <header class="ai-panel-header" @mousedown="startPanelDrag">
            <div class="header-title">
              <span class="header-icon" aria-hidden="true">✦</span>
              <span>AI 电影助手</span>
            </div>
            <div class="header-actions">
              <button type="button" class="icon-btn" title="最小化" @click.stop="minimizePanel">—</button>
              <button type="button" class="icon-btn" title="关闭" @click.stop="minimizePanel">×</button>
            </div>
          </header>
          <div class="ai-panel-body">
            <ChatPanelContent />
          </div>
        </div>
      </Transition>

      <button
        type="button"
        class="ai-fab"
        :class="{ active: panelOpen }"
        :style="{ left: `${fabPos.x}px`, top: `${fabPos.y}px` }"
        aria-label="打开 AI 电影助手"
        @mousedown="onFabMouseDown"
      >
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M12 3c4.97 0 9 3.582 9 8 0 2.21-1.12 4.21-2.94 5.66L18 21l-3.45-1.84C13.68 19.39 12.86 19.5 12 19.5c-4.97 0-9-3.582-9-8s4.03-8 9-8z"
            stroke="currentColor"
            stroke-width="1.6"
          />
          <circle cx="9" cy="11" r="1.1" fill="currentColor" />
          <circle cx="12" cy="11" r="1.1" fill="currentColor" />
          <circle cx="15" cy="11" r="1.1" fill="currentColor" />
        </svg>
      </button>
    </div>
  </Teleport>
</template>

<style scoped>
.ai-float-root {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 10000;
}

.ai-panel {
  position: fixed;
  width: min(400px, calc(100vw - 32px));
  height: min(560px, calc(100vh - 100px));
  display: flex;
  flex-direction: column;
  pointer-events: auto;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.22), 0 0 0 1px rgba(15, 23, 42, 0.06);
  border-radius: 14px;
  overflow: hidden;
}

.ai-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  color: #fff;
  cursor: grab;
  user-select: none;
  flex-shrink: 0;
}

.ai-panel-header:active { cursor: grabbing; }

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.875rem;
  font-weight: 600;
}

.header-icon { opacity: 0.9; }

.header-actions {
  display: flex;
  gap: 4px;
}

.icon-btn {
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  font-size: 1.1rem;
  line-height: 1;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}

.icon-btn:hover {
  background: rgba(255, 255, 255, 0.28);
}

.ai-panel-body {
  flex: 1;
  min-height: 0;
  padding: 10px 12px 12px;
  background: var(--color-surface);
}

.ai-fab {
  position: fixed;
  width: 56px;
  height: 56px;
  border: none;
  border-radius: 50%;
  pointer-events: auto;
  cursor: grab;
  color: #fff;
  background: linear-gradient(145deg, var(--color-primary), var(--color-secondary));
  box-shadow: 0 8px 24px rgba(30, 64, 175, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.2s, box-shadow 0.2s;
}

.ai-fab:hover {
  transform: scale(1.06);
  box-shadow: 0 10px 28px rgba(30, 64, 175, 0.5);
}

.ai-fab.active {
  transform: scale(0.94);
  opacity: 0.92;
}

.ai-fab:active { cursor: grabbing; }

.panel-slide-enter-active,
.panel-slide-leave-active {
  transition: opacity 0.2s, transform 0.2s;
}

.panel-slide-enter-from,
.panel-slide-leave-to {
  opacity: 0;
  transform: translateY(12px) scale(0.98);
}

@media (max-width: 480px) {
  .ai-panel {
    width: calc(100vw - 16px);
    height: calc(100vh - 80px);
    left: 8px !important;
    top: 8px !important;
  }
}
</style>
