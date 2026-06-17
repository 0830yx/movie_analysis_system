<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import MovieCard from '../components/MovieCard.vue'
import { auth, watchlists } from '../api'

const route = useRoute()
const router = useRouter()
const data = ref(null)
const loading = ref(true)
const message = ref('')
const currentUser = ref(null)

const watchlistId = computed(() => Number(route.params.id))
const isOwner = computed(() => data.value && currentUser.value && data.value.watchlist.user_id === currentUser.value.id)

async function load() {
  if (!watchlistId.value) return
  loading.value = true
  message.value = ''
  try {
    const tasks = [watchlists.get(watchlistId.value)]
    if (localStorage.getItem('token')) tasks.push(auth.me())
    const [wlRes, meRes] = await Promise.all(tasks)
    data.value = wlRes.data
    if (meRes) currentUser.value = meRes.data
  } catch (e) {
    data.value = null
    message.value = e.response?.status === 403 ? '该片单为私密' : '片单不存在或加载失败'
  } finally {
    loading.value = false
  }
}

async function toggleSave() {
  if (!localStorage.getItem('token')) {
    router.push('/login')
    return
  }
  const wl = data.value.watchlist
  if (wl.saved) {
    await watchlists.unsave(wl.id)
    wl.saved = false
    message.value = '已取消收藏片单'
  } else {
    await watchlists.save(wl.id)
    wl.saved = true
    message.value = '已收藏片单'
  }
}

async function removeMovie(movieId) {
  if (!confirm('从片单中移除这部电影？')) return
  await watchlists.removeMovie(watchlistId.value, movieId)
  data.value.movies = data.value.movies.filter((m) => m.id !== movieId)
  data.value.watchlist.item_count -= 1
}

watch(() => route.params.id, load, { immediate: true })
</script>

<template>
  <div v-if="loading" class="page"><p class="loading-hint">加载中…</p></div>

  <div v-else-if="data" class="page watchlist-page">
    <header class="surface-card watchlist-header">
      <p class="eyebrow">
        <router-link :to="`/users/${data.watchlist.owner.id}`">
          {{ data.watchlist.owner.nickname || data.watchlist.owner.username }}
        </router-link>
        的片单
      </p>
      <h1 class="page-title">{{ data.watchlist.title }}</h1>
      <p v-if="data.watchlist.description" class="page-desc">{{ data.watchlist.description }}</p>
      <p class="meta-line">
        {{ data.watchlist.item_count }} 部电影 · {{ data.watchlist.is_public ? '公开' : '私密' }}
      </p>
      <div class="actions">
        <button
          v-if="!isOwner && data.watchlist.is_public"
          type="button"
          class="btn"
          :class="data.watchlist.saved ? 'btn-ghost' : 'btn-primary'"
          @click="toggleSave"
        >
          {{ data.watchlist.saved ? '已收藏片单' : '收藏片单' }}
        </button>
        <router-link v-if="isOwner" to="/profile" class="btn btn-ghost">管理片单</router-link>
      </div>
      <p v-if="message" class="message-success">{{ message }}</p>
    </header>

    <div v-if="data.movies.length" class="grid-movies">
      <div v-for="m in data.movies" :key="m.id" class="watchlist-movie">
        <MovieCard :movie="m" />
        <p v-if="m.note" class="movie-note">{{ m.note }}</p>
        <button v-if="isOwner" type="button" class="remove-btn" @click="removeMovie(m.id)">移除</button>
      </div>
    </div>
    <div v-else class="empty-state surface-card">
      <p>片单还是空的</p>
    </div>
  </div>

  <div v-else class="page surface-card empty-state">
    <p>{{ message || '片单不存在' }}</p>
    <router-link to="/" class="btn btn-primary">返回首页</router-link>
  </div>
</template>

<style scoped>
.watchlist-header {
  padding: var(--space-xl);
  margin-bottom: var(--space-xl);
}

.eyebrow {
  margin: 0 0 var(--space-sm);
  font-size: var(--text-label);
  color: var(--color-muted);
}

.eyebrow a {
  color: var(--color-primary);
  text-decoration: none;
}

.meta-line {
  margin: 0 0 var(--space-md);
  font-size: var(--text-label);
  color: var(--color-muted);
}

.actions {
  display: flex;
  gap: var(--space-sm);
}

.watchlist-movie {
  position: relative;
}

.movie-note {
  margin: var(--space-xs) 0 0;
  font-size: 0.6875rem;
  color: var(--color-muted);
  padding: 0 var(--space-xs);
}

.remove-btn {
  display: block;
  margin: var(--space-xs) auto 0;
  border: none;
  background: none;
  color: #dc2626;
  font-size: 0.6875rem;
  cursor: pointer;
}

.loading-hint,
.empty-state {
  text-align: center;
  padding: var(--space-xl);
  color: var(--color-muted);
}
</style>
