<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import MovieCard from '../components/MovieCard.vue'
import MovieReviews from '../components/MovieReviews.vue'
import SkeletonCard from '../components/SkeletonCard.vue'
import { movies, recommend, reviews, users, watchlists } from '../api'
import { posterUrl } from '../utils/poster.js'

const route = useRoute()
const movie = ref(null)
const similar = ref([])
const similarLoading = ref(false)
const favorited = ref(false)
const userScore = ref(7)
const userWatchlists = ref([])
const selectedWatchlist = ref('')
const message = ref('')
const loading = ref(true)
const isLoggedIn = computed(() => !!localStorage.getItem('token'))
let loadSeq = 0

function formatScore(value) {
  const score = Number(value)
  return Number.isFinite(score) ? score.toFixed(1) : '—'
}

async function loadSimilar(id, seq) {
  similarLoading.value = true
  try {
    const { data: sim } = await recommend.similar(id, { limit: 8 })
    if (seq !== loadSeq) return
    similar.value = sim.items || []
  } catch {
    if (seq === loadSeq) similar.value = []
  } finally {
    if (seq === loadSeq) similarLoading.value = false
  }
}

async function loadFavorite(id, seq) {
  if (!localStorage.getItem('token')) return
  try {
    const { data } = await users.checkFavorite(id)
    if (seq === loadSeq) favorited.value = data.favorited
  } catch {
    /* ignore */
  }
}

async function loadUserRating(id, seq) {
  if (!localStorage.getItem('token')) return
  try {
    const { data } = await reviews.mine(id)
    if (seq !== loadSeq) return
    if (data.score != null) userScore.value = data.score
  } catch {
    /* ignore */
  }
}

async function loadWatchlists(seq) {
  if (!localStorage.getItem('token')) return
  try {
    const { data } = await watchlists.list({ mine: true })
    if (seq !== loadSeq) return
    userWatchlists.value = data.items || []
    if (userWatchlists.value.length) selectedWatchlist.value = userWatchlists.value[0].id
  } catch {
    /* ignore */
  }
}

async function addToWatchlist() {
  if (!localStorage.getItem('token')) {
    message.value = '请先登录'
    return
  }
  if (!selectedWatchlist.value) {
    message.value = '请先在个人主页创建片单'
    return
  }
  await watchlists.addMovie(selectedWatchlist.value, movie.value.id)
  message.value = '已加入片单'
}

async function load(movieId) {
  const id = movieId || route.params.id
  if (!id) {
    loading.value = false
    message.value = '无效的电影 ID'
    return
  }

  const seq = ++loadSeq
  loading.value = true
  similarLoading.value = false
  message.value = ''
  movie.value = null
  similar.value = []
  favorited.value = false

  try {
    const { data: m } = await movies.get(id)
    if (seq !== loadSeq) return
    movie.value = m
    loadSimilar(id, seq)
    loadFavorite(id, seq)
    loadUserRating(id, seq)
    loadWatchlists(seq)
  } catch {
    if (seq !== loadSeq) return
    movie.value = null
    message.value = '加载失败，请确认后端服务已启动后重试'
  } finally {
    if (seq === loadSeq) loading.value = false
  }
}

async function submitRating() {
  if (!localStorage.getItem('token')) {
    message.value = '请先登录后再评分'
    return
  }
  await users.rate({ movie_id: movie.value.id, score: userScore.value })
  message.value = `已评分 ${userScore.value} 分`
}

async function toggleFavorite() {
  if (!localStorage.getItem('token')) {
    message.value = '请先登录后再收藏'
    return
  }
  const id = movie.value.id
  if (favorited.value) {
    await users.removeFavorite(id)
    favorited.value = false
    message.value = '已取消收藏'
  } else {
    await users.addFavorite(id)
    favorited.value = true
    message.value = '已加入收藏'
  }
}

watch(
  () => route.params.id,
  (id) => {
    if (!id) return
    window.scrollTo(0, 0)
    load(id)
  },
  { immediate: true },
)
</script>

<template>
  <div v-if="loading" class="page detail-loading">
    <div class="header skeleton-layout">
      <div class="poster-frame skeleton" aria-hidden="true" />
      <div class="meta-skeleton">
        <div class="line skeleton" style="width: 70%; height: 28px" />
        <div class="line skeleton" style="width: 90%; height: 14px; margin-top: 12px" />
        <div class="line skeleton" style="width: 50%; height: 14px; margin-top: 8px" />
      </div>
    </div>
  </div>

  <article v-else-if="movie" class="page detail">
    <div class="header">
      <div class="poster-frame">
        <img
          v-if="movie.poster_url"
          :src="posterUrl(movie.poster_url, 'w342')"
          :alt="`${movie.title} 海报`"
          class="poster"
          width="200"
          height="300"
          decoding="async"
          fetchpriority="high"
        />
        <div v-else class="no-poster" aria-hidden="true">{{ movie.title?.[0] }}</div>
      </div>
      <div class="meta">
        <h1 class="page-title">{{ movie.title }}</h1>
        <p v-if="movie.tagline" class="tagline">{{ movie.tagline }}</p>
        <dl class="stats">
          <div><dt>评分</dt><dd>{{ formatScore(movie.vote_average) }} <span class="muted">({{ movie.vote_count }} 票)</span></dd></div>
          <div v-if="movie.release_date"><dt>上映</dt><dd>{{ movie.release_date }}</dd></div>
          <div v-if="movie.runtime"><dt>时长</dt><dd>{{ movie.runtime }} 分钟</dd></div>
          <div v-if="movie.director"><dt>导演</dt><dd>{{ movie.director }}</dd></div>
        </dl>
        <ul v-if="movie.genres?.length" class="genres">
          <li v-for="(g, i) in movie.genres" :key="g.id ?? g.name ?? i">{{ g.name }}</li>
        </ul>
        <p class="overview">{{ movie.overview || '暂无简介' }}</p>
        <div class="actions">
          <button type="button" class="btn btn-primary" @click="toggleFavorite">
            {{ favorited ? '取消收藏' : '收藏影片' }}
          </button>
          <label v-if="isLoggedIn" class="rate">
            <span>我的评分</span>
            <input v-model.number="userScore" type="range" min="0.5" max="10" step="0.5" />
            <button type="button" class="btn btn-ghost" @click="submitRating">{{ userScore }}</button>
          </label>
          <router-link v-else-if="!isLoggedIn" to="/login" class="btn btn-ghost">登录后评分</router-link>
          <div v-if="userWatchlists.length" class="watchlist-add">
            <select v-model="selectedWatchlist">
              <option v-for="wl in userWatchlists" :key="wl.id" :value="wl.id">{{ wl.title }}</option>
            </select>
            <button type="button" class="btn btn-ghost" @click="addToWatchlist">加入片单</button>
          </div>
        </div>
        <p v-if="message" class="message-success" role="status">{{ message }}</p>
      </div>
    </div>

    <MovieReviews v-if="movie.id" :movie-id="movie.id" :user-score="userScore" />

    <section class="section similar-section">
      <div class="section-header">
        <h2 class="section-title">相似推荐</h2>
        <span v-if="similarLoading" class="similar-status">加载中…</span>
      </div>
      <div v-if="similar.length" class="grid-movies">
        <MovieCard v-for="m in similar" :key="m.id" :movie="m" />
      </div>
      <div v-else-if="similarLoading" class="grid-movies">
        <SkeletonCard v-for="n in 4" :key="n" />
      </div>
      <p v-else class="similar-empty">暂无相似推荐</p>
    </section>
  </article>

  <div v-else class="page detail-error surface-card">
    <p class="message-error">{{ message || '未找到该电影' }}</p>
    <router-link to="/movies" class="btn btn-primary">返回电影库</router-link>
  </div>
</template>

<style scoped>
.detail-loading .skeleton-layout {
  display: flex;
  gap: var(--space-xl);
}

.detail-loading .poster-frame {
  width: 200px;
  flex-shrink: 0;
}

.meta-skeleton { flex: 1; }

.detail-error {
  text-align: center;
  padding: var(--space-2xl);
}

.detail-error .message-error {
  margin: 0 0 var(--space-md);
}

.header {
  display: flex;
  gap: var(--space-xl);
  margin-bottom: var(--space-2xl);
  align-items: flex-start;
}

.poster-frame {
  width: 200px;
  flex-shrink: 0;
  aspect-ratio: 2 / 3;
  border-radius: var(--radius-md);
  overflow: hidden;
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-md);
  background: var(--color-surface-muted);
}

.poster {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center top;
}

.no-poster {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-heading);
  font-size: 2.5rem;
  color: var(--color-muted);
}

.meta {
  flex: 1;
  min-width: 0;
}

.tagline {
  color: var(--color-muted);
  font-style: italic;
  margin: 0 0 var(--space-md);
  max-width: 55ch;
}

.stats {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: var(--space-sm);
  margin: 0 0 var(--space-md);
}

.stats div { margin: 0; }

.stats dt {
  font-size: 0.6875rem;
  color: var(--color-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 2px;
}

.stats dd { margin: 0; font-weight: 600; }

.stats .muted {
  font-weight: 400;
  color: var(--color-muted);
  font-size: var(--text-label);
}

.genres {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-xs);
  list-style: none;
  padding: 0;
  margin: 0 0 var(--space-md);
}

.genres li {
  background: var(--color-surface-muted);
  color: var(--color-primary);
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  font-size: var(--text-label);
  font-weight: 500;
  transition: background 0.2s ease;
}

.genres li:hover {
  background: #eff6ff;
}

.overview {
  color: var(--color-muted);
  line-height: 1.6;
  max-width: 65ch;
  margin: 0 0 var(--space-lg);
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-md);
  align-items: center;
}

.watchlist-add {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.watchlist-add select {
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  padding: 6px 10px;
  font: inherit;
  font-size: var(--text-label);
  background: var(--color-surface);
}

.rate {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-label);
  color: var(--color-muted);
}

.rate input { accent-color: var(--color-cta); }

.similar-status {
  font-size: var(--text-label);
  color: var(--color-muted);
}

.similar-empty {
  color: var(--color-muted);
  font-size: var(--text-label);
  margin: 0;
}

@media (max-width: 640px) {
  .header { flex-direction: column; align-items: center; }
  .poster-frame { width: 160px; }
  .detail-loading .poster-frame { width: 160px; }
  .meta { width: 100%; }
}
</style>
