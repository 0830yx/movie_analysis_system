<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { admin } from '../api'

const router = useRouter()
const stats = ref(null)
const users = ref([])
const pipelineResult = ref(null)
const loading = ref(false)

onMounted(async () => {
  if (!localStorage.getItem('token')) {
    router.push('/login')
    return
  }
  try {
    const [s, u] = await Promise.all([admin.stats(), admin.users()])
    stats.value = s.data
    users.value = u.data.items || []
  } catch {
    router.push('/')
  }
})

async function runPipeline() {
  loading.value = true
  pipelineResult.value = null
  try {
    const { data } = await admin.pipeline(5000)
    pipelineResult.value = data
    const s = await admin.stats()
    stats.value = s.data
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="page">
    <h1 class="page-title">系统管理</h1>
    <p class="page-desc">数据流水线控制与用户概览。</p>

    <div v-if="stats" class="summary">
      <div class="stat-tile"><span class="value">{{ stats.movies }}</span><span class="label">电影</span></div>
      <div class="stat-tile"><span class="value">{{ stats.users }}</span><span class="label">用户</span></div>
      <div class="stat-tile"><span class="value">{{ stats.ratings }}</span><span class="label">评分</span></div>
      <div class="stat-tile"><span class="value">{{ stats.favorites }}</span><span class="label">收藏</span></div>
    </div>

    <section class="section surface-card">
      <h2 class="section-title">数据流水线</h2>
      <p class="page-desc">爬取 → 预处理 → 入库 → 分析</p>
      <button type="button" class="btn btn-primary" :disabled="loading" @click="runPipeline">
        {{ loading ? '运行中...' : '运行完整流水线' }}
      </button>
      <pre v-if="pipelineResult" class="result">{{ JSON.stringify(pipelineResult, null, 2) }}</pre>
    </section>

    <section class="section">
      <h2 class="section-title">用户列表</h2>
      <div class="table-wrap surface-card">
        <table>
          <thead>
            <tr><th>ID</th><th>用户名</th><th>邮箱</th><th>管理员</th></tr>
          </thead>
          <tbody>
            <tr v-for="u in users" :key="u.id">
              <td>{{ u.id }}</td>
              <td>{{ u.username }}</td>
              <td>{{ u.email }}</td>
              <td>{{ u.is_admin ? '是' : '否' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-md);
  margin-bottom: var(--space-xl);
}
.result {
  margin-top: var(--space-md);
  background: var(--color-bg);
  padding: var(--space-md);
  border-radius: var(--radius-sm);
  font-size: 0.75rem;
  color: var(--color-muted);
  overflow-x: auto;
}
.table-wrap { overflow-x: auto; padding: 0; }
table { width: 100%; border-collapse: collapse; }
th, td {
  padding: 12px var(--space-md);
  text-align: left;
  border-bottom: 1px solid var(--color-border);
  font-size: var(--text-label);
}
th { color: var(--color-muted); font-weight: 500; }
@media (max-width: 640px) {
  .summary { grid-template-columns: repeat(2, 1fr); }
}
</style>
