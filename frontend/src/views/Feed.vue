<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { posterUrl } from '../utils/poster.js'
import { social } from '../api'

const router = useRouter()
const items = ref([])
const loading = ref(true)
const error = ref('')

function formatDate(value) {
  if (!value) return ''
  return value.slice(0, 16).replace('T', ' ')
}

function eventText(item) {
  const name = item.user?.nickname || item.user?.username || '用户'
  if (item.type === 'review') return `${name} 发表了短评`
  if (item.type === 'favorite') return `${name} 收藏了电影`
  if (item.type === 'watchlist') return `${name} 更新了片单`
  return `${name} 有新动态`
}

async function load() {
  if (!localStorage.getItem('token')) {
    router.push('/login')
    return
  }
  loading.value = true
  error.value = ''
  try {
    const { data } = await social.feed({ page_size: 30 })
    items.value = data.items || []
  } catch {
    error.value = '加载动态失败'
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page feed-page">
    <header class="page-head">
      <h1 class="page-title">关注动态</h1>
      <p class="page-desc">查看你关注的影迷最近在看什么、评了什么。</p>
    </header>

    <div v-if="loading" class="loading-hint">加载中…</div>
    <p v-else-if="error" class="message-error">{{ error }}</p>
    <div v-else-if="!items.length" class="surface-card empty-state">
      <p>还没有动态。去 <router-link to="/movies">电影库</router-link> 发现影迷，或在短评中点击作者关注他们。</p>
    </div>

    <div v-else class="feed-list">
      <article v-for="(item, idx) in items" :key="`${item.type}-${idx}`" class="feed-item surface-card">
        <header class="feed-head">
          <router-link :to="`/users/${item.user.id}`" class="author-link">
            <span class="avatar">{{ item.user.initial }}</span>
            <div>
              <strong>{{ eventText(item) }}</strong>
              <time>{{ formatDate(item.created_at) }}</time>
            </div>
          </router-link>
        </header>

        <div v-if="item.type === 'review' && item.movie" class="feed-body">
          <router-link :to="`/movies/${item.movie.id}`" class="movie-row">
            <img
              v-if="item.movie.poster_url"
              :src="posterUrl(item.movie.poster_url, 'w92')"
              :alt="item.movie.title"
              class="thumb"
            />
            <div>
              <h3>{{ item.movie.title }}</h3>
              <span v-if="item.review?.score != null" class="score">{{ item.review.score.toFixed(1) }} 分</span>
            </div>
          </router-link>
          <p class="review-snippet">{{ item.review?.content }}</p>
        </div>

        <div v-else-if="item.type === 'favorite' && item.movie" class="feed-body">
          <router-link :to="`/movies/${item.movie.id}`" class="movie-row">
            <img
              v-if="item.movie.poster_url"
              :src="posterUrl(item.movie.poster_url, 'w92')"
              :alt="item.movie.title"
              class="thumb"
            />
            <h3>{{ item.movie.title }}</h3>
          </router-link>
        </div>

        <div v-else-if="item.type === 'watchlist' && item.watchlist" class="feed-body">
          <router-link :to="`/watchlists/${item.watchlist.id}`" class="watchlist-link">
            <h3>{{ item.watchlist.title }}</h3>
            <p>{{ item.watchlist.item_count }} 部电影 · {{ item.watchlist.description || '暂无描述' }}</p>
          </router-link>
        </div>
      </article>
    </div>
  </div>
</template>

<style scoped>
.page-head { margin-bottom: var(--space-xl); }
.page-desc { margin-bottom: 0; }

.loading-hint {
  color: var(--color-muted);
  font-size: var(--text-label);
}

.empty-state {
  text-align: center;
  padding: var(--space-xl);
  color: var(--color-muted);
}

.feed-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.feed-item {
  padding: var(--space-md);
}

.feed-head {
  margin-bottom: var(--space-md);
}

.author-link {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  text-decoration: none;
  color: inherit;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--color-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  flex-shrink: 0;
}

.author-link strong {
  display: block;
  font-size: var(--text-label);
  color: var(--color-ink);
}

.author-link time {
  display: block;
  font-size: 0.6875rem;
  color: var(--color-muted);
  margin-top: 2px;
}

.movie-row {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  text-decoration: none;
  color: inherit;
  margin-bottom: var(--space-sm);
}

.movie-row h3 {
  margin: 0;
  font-size: 1rem;
  color: var(--color-primary);
}

.thumb {
  width: 48px;
  height: 72px;
  object-fit: cover;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
}

.score {
  font-size: 0.75rem;
  color: var(--color-cta);
  font-weight: 600;
}

.review-snippet {
  margin: 0;
  color: var(--color-muted);
  line-height: 1.55;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.watchlist-link {
  text-decoration: none;
  color: inherit;
}

.watchlist-link h3 {
  margin: 0 0 4px;
  color: var(--color-primary);
}

.watchlist-link p {
  margin: 0;
  font-size: var(--text-label);
  color: var(--color-muted);
}
</style>
