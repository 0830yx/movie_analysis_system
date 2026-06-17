<script setup>
import { onMounted, ref, watch } from 'vue'
import MovieCard from '../components/MovieCard.vue'
import SkeletonCard from '../components/SkeletonCard.vue'
import { movies } from '../api'

const items = ref([])
const total = ref(0)
const page = ref(1)
const q = ref('')
const genre = ref('')
const sort = ref('popularity')
const genres = ref([])
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const { data } = await movies.list({
      q: q.value,
      genre: genre.value,
      sort: sort.value,
      page: page.value,
      page_size: 20,
    })
    items.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  const { data } = await movies.genres()
  genres.value = data.slice(0, 15)
  await load()
})

watch([page, sort], load)

function search() {
  page.value = 1
  load()
}
</script>

<template>
  <div class="page">
    <header class="page-head" v-reveal>
      <p class="eyebrow">Archive</p>
      <h1 class="page-title">电影库</h1>
      <p class="page-desc">搜索、筛选并浏览 TMDB 自建库中的 {{ total.toLocaleString() }} 部电影。</p>
    </header>

    <form class="filters surface-card" v-reveal="{ delay: 60 }" @submit.prevent="search">
      <input v-model="q" class="input" type="search" placeholder="搜索标题或简介..." aria-label="搜索电影" />
      <select v-model="genre" class="select" aria-label="体裁筛选" @change="search">
        <option value="">全部体裁</option>
        <option v-for="g in genres" :key="g.name" :value="g.name">{{ g.name }} ({{ g.count }})</option>
      </select>
      <select v-model="sort" class="select" aria-label="排序方式">
        <option value="popularity">按热度</option>
        <option value="rating">按评分</option>
        <option value="revenue">按票房</option>
        <option value="date">按日期</option>
      </select>
      <button type="submit" class="btn btn-primary">搜索</button>
    </form>

    <div v-if="loading" class="grid-movies">
      <SkeletonCard v-for="n in 12" :key="n" />
    </div>
    <div v-else-if="items.length" class="grid-movies">
      <MovieCard v-for="m in items" :key="m.id" :movie="m" />
    </div>
    <div v-else class="empty-state surface-card">
      <p>未找到匹配的电影，试试其他关键词或体裁。</p>
      <button type="button" class="btn btn-ghost" @click="q = ''; genre = ''; search()">清除筛选</button>
    </div>

    <nav v-if="total > 20" class="pager" aria-label="分页">
      <button type="button" class="btn btn-ghost" :disabled="page <= 1" @click="page--">上一页</button>
      <span class="pager-info">第 {{ page }} 页 · 共 {{ total }} 部</span>
      <button type="button" class="btn btn-ghost" :disabled="page * 20 >= total" @click="page++">下一页</button>
    </nav>
  </div>
</template>

<style scoped>
.page-head { margin-bottom: var(--space-md); }
.filters { margin-bottom: var(--space-lg); }
.filters .input { flex: 1; min-width: 180px; }
.pager-info {
  font-size: var(--text-label);
  color: var(--color-muted);
}
</style>
