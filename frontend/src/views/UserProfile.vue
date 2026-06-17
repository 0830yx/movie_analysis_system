<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ReviewCard from '../components/ReviewCard.vue'
import { posterUrl } from '../utils/poster.js'
import { auth, reviews, social, watchlists } from '../api'

const route = useRoute()
const router = useRouter()
const profile = ref(null)
const userReviews = ref([])
const userWatchlists = ref([])
const currentUser = ref(null)
const loading = ref(true)
const followLoading = ref(false)

const userId = computed(() => Number(route.params.id))

async function load() {
  if (!userId.value) return
  loading.value = true
  try {
    const tasks = [
      social.profile(userId.value),
      reviews.userReviews(userId.value, { page_size: 10 }),
      watchlists.userLists(userId.value),
    ]
    if (localStorage.getItem('token')) {
      tasks.push(auth.me())
    }
    const results = await Promise.all(tasks)
    profile.value = results[0].data
    userReviews.value = results[1].data.items || []
    userWatchlists.value = results[2].data.items || []
    if (results[3]) currentUser.value = results[3].data
  } catch {
    profile.value = null
  } finally {
    loading.value = false
  }
}

async function toggleFollow() {
  if (!localStorage.getItem('token')) {
    router.push('/login')
    return
  }
  followLoading.value = true
  try {
    if (profile.value.following) {
      await social.unfollow(userId.value)
      profile.value.following = false
      profile.value.stats.followers_count -= 1
    } else {
      await social.follow(userId.value)
      profile.value.following = true
      profile.value.stats.followers_count += 1
    }
  } finally {
    followLoading.value = false
  }
}

watch(() => route.params.id, load, { immediate: true })
</script>

<template>
  <div v-if="loading" class="page"><p class="loading-hint">加载中…</p></div>

  <div v-else-if="profile" class="page user-profile-page">
    <header class="profile-hero surface-card">
      <div class="hero-main">
        <span class="avatar-lg">{{ profile.user.initial }}</span>
        <div>
          <h1 class="page-title">{{ profile.user.nickname || profile.user.username }}</h1>
          <p class="page-desc">@{{ profile.user.username }}</p>
        </div>
      </div>
      <div class="hero-stats">
        <span><strong>{{ profile.stats.reviews_count }}</strong> 短评</span>
        <span><strong>{{ profile.stats.public_watchlists_count }}</strong> 片单</span>
        <span><strong>{{ profile.stats.followers_count }}</strong> 粉丝</span>
        <span><strong>{{ profile.stats.following_count }}</strong> 关注</span>
      </div>
      <button
        v-if="!profile.user.is_self"
        type="button"
        class="btn"
        :class="profile.following ? 'btn-ghost' : 'btn-primary'"
        :disabled="followLoading"
        @click="toggleFollow"
      >
        {{ profile.following ? '已关注' : '关注' }}
      </button>
      <router-link v-else to="/profile" class="btn btn-ghost">编辑我的主页</router-link>
    </header>

    <section v-if="userWatchlists.length" class="section">
      <h2 class="section-title">片单</h2>
      <div class="watchlist-grid">
        <router-link
          v-for="wl in userWatchlists"
          :key="wl.id"
          :to="`/watchlists/${wl.id}`"
          class="watchlist-card surface-card"
        >
          <h3>{{ wl.title }}</h3>
          <p>{{ wl.item_count }} 部 · {{ wl.is_public ? '公开' : '私密' }}</p>
        </router-link>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">短评</h2>
      <div v-if="userReviews.length" class="review-list">
        <article v-for="item in userReviews" :key="item.review.id" class="review-wrap surface-card">
          <router-link :to="`/movies/${item.movie.id}`" class="movie-link">
            <img
              v-if="item.movie.poster_url"
              :src="posterUrl(item.movie.poster_url, 'w92')"
              :alt="item.movie.title"
            />
            <span>{{ item.movie.title }}</span>
          </router-link>
          <ReviewCard :review="item.review" plain show-replies />
        </article>
      </div>
      <p v-else class="empty-hint">暂无公开短评</p>
    </section>
  </div>

  <div v-else class="page surface-card empty-state">
    <p>用户不存在</p>
    <router-link to="/" class="btn btn-primary">返回首页</router-link>
  </div>
</template>

<style scoped>
.profile-hero {
  padding: var(--space-xl);
  margin-bottom: var(--space-xl);
}

.hero-main {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  margin-bottom: var(--space-md);
}

.avatar-lg {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: var(--color-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  font-weight: 700;
}

.hero-stats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-lg);
  margin-bottom: var(--space-md);
  font-size: var(--text-label);
  color: var(--color-muted);
}

.hero-stats strong {
  color: var(--color-ink);
  margin-right: 4px;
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
  transition: border-color 0.2s;
}

.watchlist-card:hover {
  border-color: var(--color-primary);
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

.review-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.review-wrap {
  padding: var(--space-md);
}

.movie-link {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  margin-bottom: var(--space-md);
  text-decoration: none;
  color: var(--color-primary);
  font-weight: 600;
  font-size: var(--text-label);
}

.movie-link img {
  width: 32px;
  height: 48px;
  object-fit: cover;
  border-radius: var(--radius-sm);
}

.loading-hint,
.empty-hint {
  color: var(--color-muted);
}

.empty-state {
  text-align: center;
  padding: var(--space-xl);
}
</style>
