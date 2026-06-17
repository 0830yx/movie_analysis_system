<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { openAiPanel } from '../composables/useAiFloat.js'

const router = useRouter()

onMounted(() => {
  openAiPanel()
  router.replace('/')
})
</script>

<template>
  <div class="page">
    <p class="page-desc">正在打开 AI 助手悬浮窗…</p>
  </div>
</template>
