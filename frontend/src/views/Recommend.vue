<script setup>
import { onActivated, onMounted, ref } from 'vue'
import MovieCard from '../components/MovieCard.vue'
import SkeletonCard from '../components/SkeletonCard.vue'
import { recommend } from '../api'

const popular = ref([])
const personal = ref([])
const loading = ref(true)

async function loadRecommendations() {
  loading.value = true
  try {
    const { data: pop } = await recommend.popular()
    popular.value = pop.items || []
    if (localStorage.getItem('token')) {
      const { data } = await recommend.personal()
      personal.value = data.items || []
    } else {
      personal.value = []
    }
  } finally {
    loading.value = false
  }
}

onMounted(loadRecommendations)
onActivated(loadRecommendations)
</script>

<template>
  <div class="page">
    <header v-reveal v-stagger="{ delay: 80, step: 70 }">
      <h1 class="page-title">个性化推荐</h1>
      <p class="page-desc">基于 TF-IDF 内容相似度与协同信号，为你发现可能喜欢的电影。</p>
    </header>

    <section v-if="personal.length" class="section">
      <h2 class="section-title" v-reveal>猜你喜欢</h2>
      <div class="grid-movies">
        <MovieCard v-for="m in personal" :key="m.id" :movie="m" />
      </div>
    </section>

    <div v-else-if="!loading" class="surface-card empty-hint" v-reveal>
      <p>登录并为电影评分或收藏，系统将据此生成个性化推荐。</p>
      <router-link to="/login" class="btn btn-primary">去登录</router-link>
    </div>

    <section class="section">
      <h2 class="section-title" v-reveal>热门推荐</h2>
      <div v-if="loading" class="grid-movies">
        <SkeletonCard v-for="n in 8" :key="n" />
      </div>
      <div v-else class="grid-movies">
        <MovieCard v-for="m in popular" :key="m.id" :movie="m" />
      </div>
    </section>
  </div>
</template>

<style scoped>
.empty-hint {
  text-align: center;
  margin-bottom: var(--space-xl);
  color: var(--color-muted);
}
.empty-hint p { margin: 0 0 var(--space-md); }
</style>
