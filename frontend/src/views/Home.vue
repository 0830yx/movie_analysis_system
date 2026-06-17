<script setup>
import { onMounted, ref } from 'vue'
import MovieCard from '../components/MovieCard.vue'
import SkeletonCard from '../components/SkeletonCard.vue'
import { analytics, recommend } from '../api'
import { openAiPanel } from '../composables/useAiFloat.js'

const popular = ref([])
const personalized = ref([])
const summary = ref(null)
const loadingPopular = ref(true)
const loadingPersonal = ref(false)
const error = ref('')

const isLoggedIn = () => !!localStorage.getItem('token')

async function loadPopular() {
  loadingPopular.value = true
  try {
    const { data } = await recommend.popular(12)
    popular.value = data.items || []
  } catch {
    error.value = '加载热门电影失败，请确认后端服务已启动'
  } finally {
    loadingPopular.value = false
  }
}

async function loadPersonalized() {
  if (!isLoggedIn()) {
    personalized.value = []
    return
  }
  loadingPersonal.value = true
  try {
    const { data } = await recommend.personal(8)
    personalized.value = data.items || []
  } catch {
    personalized.value = []
  } finally {
    loadingPersonal.value = false
  }
}

async function loadSummary() {
  try {
    const { data } = await analytics.summary()
    summary.value = data
  } catch {
    summary.value = null
  }
}

onMounted(() => {
  loadPopular()
  loadSummary()
  loadPersonalized()
})
</script>

<template>
  <div class="page home">
    <section class="hero surface-card">
      <div v-stagger="{ delay: 100, step: 85 }">
        <p class="eyebrow">TMDB 自建库 · 5000 部影片</p>
        <h1 class="page-title">影视推荐与分析系统</h1>
        <p class="page-desc">
          检索片库、查看数据趋势、向 AI 助手提问，并根据你的评分获得个性化推荐。
        </p>
      </div>

      <div v-if="summary" class="kpi-grid" v-stagger="{ delay: 380, step: 65 }">
        <div class="stat-tile">
          <span class="value">{{ summary.total_movies?.toLocaleString() }}</span>
          <span class="label">收录电影</span>
        </div>
        <div class="stat-tile">
          <span class="value">{{ summary.avg_rating }}</span>
          <span class="label">平均评分</span>
        </div>
        <div class="stat-tile">
          <span class="value">{{ summary.genre_count }}</span>
          <span class="label">体裁类型</span>
        </div>
        <div class="stat-tile">
          <span class="value">{{ Math.round(summary.avg_runtime) }}<small> 分</small></span>
          <span class="label">平均时长</span>
        </div>
      </div>

      <div class="hero-actions" v-stagger="{ delay: 680, step: 75 }">
        <router-link to="/movies" class="btn btn-primary">浏览电影库</router-link>
        <router-link to="/analytics" class="btn btn-ghost">数据洞察</router-link>
        <router-link to="/recommend" class="btn btn-ghost">个性化推荐</router-link>
      </div>
    </section>

    <nav class="bento" aria-label="功能入口" v-stagger="{ delay: 780, step: 110 }">
      <router-link to="/movies" class="bento-item">
        <h3>电影库</h3>
        <p>搜索、筛选 TMDB 自建片库</p>
      </router-link>
      <router-link to="/analytics" class="bento-item">
        <h3>数据洞察</h3>
        <p>体裁、评分、年份等可视化</p>
      </router-link>
      <button type="button" class="bento-item bento-btn" @click="openAiPanel">
        <h3>AI 助手</h3>
        <p>自然语言查询片库与数据</p>
      </button>
    </nav>

    <p v-if="error" class="message-error" role="alert">{{ error }}</p>

    <section class="section">
      <div class="section-header">
        <h2 class="section-title">热门电影</h2>
        <router-link to="/movies?sort=popularity" class="section-link">按热度浏览 →</router-link>
      </div>
      <div v-if="loadingPopular" class="grid-movies">
        <SkeletonCard v-for="n in 8" :key="n" />
      </div>
      <div v-else-if="popular.length" class="grid-movies">
        <MovieCard v-for="m in popular.slice(0, 12)" :key="m.id" :movie="m" />
      </div>
      <div v-else class="empty-state surface-card">
        <p>暂无电影数据</p>
        <router-link to="/admin" class="btn btn-primary">运行数据流水线</router-link>
      </div>
    </section>

    <section v-if="isLoggedIn()" class="section">
      <div class="section-header">
        <h2 class="section-title">为你推荐</h2>
        <router-link to="/recommend" class="section-link">查看全部 →</router-link>
      </div>
      <div v-if="loadingPersonal" class="grid-movies">
        <SkeletonCard v-for="n in 4" :key="n" />
      </div>
      <div v-else-if="personalized.length" class="grid-movies">
        <MovieCard v-for="m in personalized" :key="m.id" :movie="m" />
      </div>
      <p v-else class="section-hint">完善体裁偏好或评分收藏后，将在此展示个性化推荐</p>
    </section>
  </div>
</template>

<style scoped>
.hero { margin-bottom: var(--space-lg); }

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  margin-top: var(--space-lg);
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: var(--space-md);
  margin: var(--space-lg) 0 0;
}

.stat-tile .value small {
  font-size: 0.875rem;
  font-weight: 500;
}

.section-hint {
  color: var(--color-muted);
  font-size: var(--text-label);
  margin: 0;
}
</style>
