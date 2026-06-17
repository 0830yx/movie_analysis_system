<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import MovieCard from '../components/MovieCard.vue'
import ReviewCard from '../components/ReviewCard.vue'
import { posterUrl } from '../utils/poster.js'
import { auth, reviews, social, users, watchlists } from '../api'

const router = useRouter()
const user = ref(null)
const favorites = ref([])
const ratings = ref([])
const myReviews = ref([])
const myWatchlists = ref([])
const discoverWatchlists = ref([])
const socialStats = ref(null)
const history = ref([])
const newListTitle = ref('')
const newListDesc = ref('')
const creatingList = ref(false)
const stats = ref(null)
const chartRefs = ref({})

const C = {
  ink: '#1e3a8a',
  muted: '#64748b',
  border: '#e2e8f0',
  grid: '#f1f5f9',
  primary: '#1e40af',
  secondary: '#3b82f6',
  cta: '#f59e0b',
  palette: ['#1e40af', '#3b82f6', '#f59e0b', '#059669', '#6366f1', '#ec4899'],
}

function setChartRef(name, el) {
  if (el) chartRefs.value[name] = el
}

async function renderChart(name, option) {
  await nextTick()
  const el = chartRefs.value[name]
  if (!el) return
  const chart = echarts.init(el, { backgroundColor: 'transparent', textStyle: { color: C.muted } })
  chart.setOption(option)
  window.addEventListener('resize', () => chart.resize())
}

async function renderCharts() {
  if (!stats.value) return
  const { score_distribution: scores, genre_breakdown: genres, decade_breakdown: decades } = stats.value

  if (scores?.length) {
    await renderChart('scores', {
      title: { text: '我的评分分布', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      grid: { left: 48, right: 16, bottom: 32, top: 48 },
      xAxis: {
        type: 'category',
        data: scores.map((d) => d.range),
        axisLabel: { color: C.muted },
        axisLine: { lineStyle: { color: C.border } },
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        axisLabel: { color: C.muted },
        splitLine: { lineStyle: { color: C.grid } },
      },
      series: [{
        type: 'bar',
        data: scores.map((d) => d.count),
        itemStyle: { color: C.primary, borderRadius: [4, 4, 0, 0] },
      }],
    })
  }

  if (genres?.length) {
    await renderChart('genres', {
      title: { text: '评分电影体裁', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      tooltip: { trigger: 'item' },
      series: [{
        type: 'pie',
        radius: ['42%', '68%'],
        data: genres.map((d) => ({ name: d.genre, value: d.count })),
        label: { color: C.muted },
        itemStyle: { borderColor: '#fff', borderWidth: 2 },
        color: C.palette,
      }],
    })
  }

  if (decades?.length) {
    await renderChart('decades', {
      title: { text: '评分电影年代', left: 'center', textStyle: { color: C.ink, fontSize: 14 } },
      grid: { left: 48, right: 16, bottom: 32, top: 48 },
      xAxis: {
        type: 'category',
        data: decades.map((d) => d.decade),
        axisLabel: { color: C.muted },
        axisLine: { lineStyle: { color: C.border } },
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        axisLabel: { color: C.muted },
        splitLine: { lineStyle: { color: C.grid } },
      },
      series: [{
        type: 'bar',
        data: decades.map((d) => d.count),
        itemStyle: { color: C.cta, borderRadius: [4, 4, 0, 0] },
      }],
    })
  }
}

async function createWatchlist() {
  if (!newListTitle.value.trim()) return
  creatingList.value = true
  try {
    await watchlists.create({
      title: newListTitle.value.trim(),
      description: newListDesc.value.trim(),
      is_public: true,
    })
    newListTitle.value = ''
    newListDesc.value = ''
    const { data } = await watchlists.list({ mine: true })
    myWatchlists.value = data.items || []
  } finally {
    creatingList.value = false
  }
}

onMounted(async () => {
  if (!localStorage.getItem('token')) {
    router.push('/login')
    return
  }
  try {
    const { data: u } = await auth.me()
    user.value = u
    const [fav, rated, rev, wl, wlDiscover, hist, st, sp] = await Promise.all([
      users.favorites(),
      users.ratings(),
      reviews.myReviews(),
      watchlists.list({ mine: true }),
      watchlists.list({ mine: false }),
      users.history(),
      users.profileStats(),
      social.profile(u.id),
    ])
    favorites.value = fav.data.items || []
    ratings.value = rated.data.items || []
    myReviews.value = rev.data.items || []
    myWatchlists.value = wl.data.items || []
    discoverWatchlists.value = wlDiscover.data.items || []
    history.value = hist.data.items || []
    stats.value = st.data
    socialStats.value = sp.data.stats
    await renderCharts()
  } catch {
    router.push('/login')
  }
})
</script>

<template>
  <div v-if="user" class="page profile-page">
    <div class="surface-card profile-header">
      <h1 class="page-title">{{ user.nickname || user.username }}</h1>
      <p class="page-desc">{{ user.email }}</p>
      <div v-if="socialStats" class="social-stats">
        <router-link :to="`/users/${user.id}`">公开主页</router-link>
        · {{ socialStats.followers_count }} 粉丝 · {{ socialStats.following_count }} 关注
      </div>
    </div>

    <section v-if="stats" class="stats-grid">
      <div class="stat-card">
        <span class="stat-value">{{ stats.reviews_count ?? 0 }}</span>
        <span class="stat-label">已发短评</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{{ stats.avg_score || '—' }}</span>
        <span class="stat-label">平均评分</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{{ stats.favorites_count }}</span>
        <span class="stat-label">收藏</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{{ stats.history_count }}</span>
        <span class="stat-label">浏览过</span>
      </div>
      <div class="stat-card accent">
        <span class="stat-value">{{ stats.high_rated_count }}</span>
        <span class="stat-label">高分 (≥7)</span>
      </div>
      <div class="stat-card warn">
        <span class="stat-value">{{ stats.low_rated_count }}</span>
        <span class="stat-label">低分 (&lt;5)</span>
      </div>
    </section>

    <section v-if="stats?.ratings_count" class="section charts-section">
      <h2 class="section-title">观影画像</h2>
      <div class="charts-grid">
        <div v-if="stats.score_distribution?.length" class="chart-box surface-card">
          <div :ref="(el) => setChartRef('scores', el)" class="chart" />
        </div>
        <div v-if="stats.genre_breakdown?.length" class="chart-box surface-card">
          <div :ref="(el) => setChartRef('genres', el)" class="chart" />
        </div>
        <div v-if="stats.decade_breakdown?.length" class="chart-box surface-card">
          <div :ref="(el) => setChartRef('decades', el)" class="chart" />
        </div>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">我的影评 ({{ myReviews.length }})</h2>
      <div v-if="myReviews.length" class="my-reviews">
        <article v-for="item in myReviews" :key="item.review.id" class="my-review-item surface-card">
          <router-link :to="`/movies/${item.movie.id}`" class="movie-link">
            <img
              v-if="item.movie.poster_url"
              :src="posterUrl(item.movie.poster_url, 'w92')"
              :alt="item.movie.title"
              class="thumb"
            />
            <div v-else class="thumb placeholder">{{ item.movie.title?.[0] }}</div>
            <div>
              <h3>{{ item.movie.title }}</h3>
              <p v-if="item.movie.release_date" class="meta">{{ item.movie.release_date.slice(0, 4) }}</p>
            </div>
          </router-link>
          <ReviewCard :review="item.review" plain />
        </article>
      </div>
      <div v-else class="empty-state">
        <p>还没有发表影评</p>
        <router-link to="/movies" class="btn btn-primary">去写短评</router-link>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">我的评分 ({{ ratings.length }})</h2>
      <div v-if="ratings.length" class="grid-movies">
        <MovieCard v-for="m in ratings" :key="m.id" :movie="m" show-user-score />
      </div>
      <div v-else class="empty-state">
        <p>还没有评分的电影</p>
        <router-link to="/movies" class="btn btn-primary">去评分</router-link>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">我的片单 ({{ myWatchlists.length }})</h2>
      <form class="watchlist-form surface-card" @submit.prevent="createWatchlist">
        <input v-model="newListTitle" type="text" placeholder="片单名称" maxlength="80" required />
        <input v-model="newListDesc" type="text" placeholder="简短描述（可选）" maxlength="300" />
        <button type="submit" class="btn btn-primary btn-sm" :disabled="creatingList">创建片单</button>
      </form>
      <div v-if="myWatchlists.length" class="watchlist-grid">
        <router-link
          v-for="wl in myWatchlists"
          :key="wl.id"
          :to="`/watchlists/${wl.id}`"
          class="watchlist-card surface-card"
        >
          <h3>{{ wl.title }}</h3>
          <p>{{ wl.item_count }} 部 · {{ wl.is_public ? '公开' : '私密' }}</p>
        </router-link>
      </div>
      <div v-else class="empty-state"><p>还没有片单</p></div>
    </section>

    <section v-if="discoverWatchlists.length" class="section">
      <h2 class="section-title">发现片单</h2>
      <div class="watchlist-grid">
        <router-link
          v-for="wl in discoverWatchlists"
          :key="wl.id"
          :to="`/watchlists/${wl.id}`"
          class="watchlist-card surface-card"
        >
          <h3>{{ wl.title }}</h3>
          <p>{{ wl.owner?.nickname || wl.owner?.username }} · {{ wl.item_count }} 部</p>
        </router-link>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">我的收藏 ({{ favorites.length }})</h2>
      <div v-if="favorites.length" class="grid-movies">
        <MovieCard v-for="m in favorites" :key="m.id" :movie="m" />
      </div>
      <div v-else class="empty-state">
        <p>还没有收藏的电影</p>
        <router-link to="/movies" class="btn btn-primary">去浏览</router-link>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">浏览历史</h2>
      <div v-if="history.length" class="grid-movies">
        <MovieCard v-for="m in history" :key="m.id" :movie="m" />
      </div>
      <div v-else class="empty-state"><p>暂无浏览记录</p></div>
    </section>
  </div>
</template>

<style scoped>
.profile-header { margin-bottom: var(--space-xl); }
.profile-header .page-desc { margin-bottom: 0; }

.social-stats {
  margin-top: var(--space-sm);
  font-size: var(--text-label);
  color: var(--color-muted);
}

.social-stats a {
  color: var(--color-primary);
  text-decoration: none;
}

.watchlist-form {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  padding: var(--space-md);
  margin-bottom: var(--space-md);
}

.watchlist-form input {
  flex: 1;
  min-width: 140px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  padding: 8px 12px;
  font: inherit;
}

.watchlist-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: var(--space-md);
}

.watchlist-card {
  padding: var(--space-md);
  text-decoration: none;
  color: inherit;
}

.watchlist-card h3 {
  margin: 0 0 4px;
  font-size: 1rem;
  color: var(--color-primary);
}

.watchlist-card p {
  margin: 0;
  font-size: 0.75rem;
  color: var(--color-muted);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: var(--space-md);
  margin-bottom: var(--space-xl);
}

.stat-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  padding: var(--space-md);
  text-align: center;
}

.stat-value {
  display: block;
  font-family: var(--font-heading);
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-primary);
}

.stat-card.accent .stat-value { color: var(--color-cta); }
.stat-card.warn .stat-value { color: #dc2626; }

.stat-label {
  display: block;
  margin-top: 4px;
  font-size: 0.75rem;
  color: var(--color-muted);
}

.charts-section { margin-bottom: var(--space-xl); }

.charts-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: var(--space-md);
}

.chart-box { padding: var(--space-sm); }

.chart {
  width: 100%;
  height: 260px;
}

.my-reviews {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.my-review-item {
  padding: var(--space-md);
}

.movie-link {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  text-decoration: none;
  color: inherit;
  margin-bottom: var(--space-md);
}

.movie-link h3 {
  margin: 0 0 4px;
  font-size: 1rem;
  color: var(--color-primary);
}

.movie-link .meta {
  margin: 0;
  font-size: 0.75rem;
  color: var(--color-muted);
}

.thumb {
  width: 48px;
  height: 72px;
  object-fit: cover;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
  flex-shrink: 0;
}

.thumb.placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-surface-muted);
  font-family: var(--font-heading);
  color: var(--color-muted);
}
</style>
