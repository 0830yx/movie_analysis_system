<script setup>
import { onMounted, ref, watch } from 'vue'
import ReviewCard from './ReviewCard.vue'
import ReviewForm from './ReviewForm.vue'
import { reviews } from '../api'

const props = defineProps({
  movieId: { type: [Number, String], required: true },
  userScore: { type: Number, default: 7 },
})

const stats = ref(null)
const items = ref([])
const sort = ref('latest')
const loading = ref(true)
const submitting = ref(false)
const myReview = ref(null)
const formContent = ref('')
const formSpoiler = ref(false)
const error = ref('')
const loggedIn = ref(!!localStorage.getItem('token'))

async function loadStats() {
  try {
    const { data } = await reviews.stats(props.movieId)
    stats.value = data
  } catch {
    stats.value = { review_count: 0, avg_score: null }
  }
}

async function loadList() {
  loading.value = true
  try {
    const { data } = await reviews.list(props.movieId, { sort: sort.value, page_size: 20 })
    items.value = data.items || []
  } catch {
    items.value = []
  } finally {
    loading.value = false
  }
}

async function loadMine() {
  if (!loggedIn.value) return
  try {
    const { data } = await reviews.mine(props.movieId)
    myReview.value = data.review
    if (data.review) {
      formContent.value = data.review.content
      formSpoiler.value = data.review.has_spoiler
    }
  } catch {
    /* ignore */
  }
}

async function reload() {
  await Promise.all([loadStats(), loadList(), loadMine()])
}

async function onSubmit(payload) {
  if (!loggedIn.value) {
    error.value = '请先登录后再评论'
    return
  }
  if (payload.content.trim().length < 2) {
    error.value = '短评至少 2 个字符'
    return
  }
  submitting.value = true
  error.value = ''
  try {
    await reviews.submit(props.movieId, {
      score: props.userScore,
      content: payload.content,
      has_spoiler: payload.has_spoiler,
    })
    await reload()
  } catch (e) {
    error.value = e.response?.data?.detail || '发布失败，请稍后重试'
  } finally {
    submitting.value = false
  }
}

async function onLike(review) {
  if (!loggedIn.value) {
    error.value = '请先登录后再点赞'
    return
  }
  try {
    const { data } = await reviews.toggleLike(review.id)
    review.liked = data.liked
    review.like_count = data.like_count
  } catch {
    error.value = '点赞失败'
  }
}

async function onDelete(review) {
  if (!confirm('确定删除这条短评？')) return
  try {
    await reviews.remove(review.id)
    myReview.value = null
    formContent.value = ''
    await reload()
  } catch {
    error.value = '删除失败'
  }
}

watch(() => props.movieId, reload, { immediate: true })
watch(sort, loadList)

onMounted(() => {
  loggedIn.value = !!localStorage.getItem('token')
})
</script>

<template>
  <section class="reviews-section section">
    <div class="section-header">
      <h2 class="section-title">影迷说</h2>
      <div v-if="stats" class="stats-line">
        <span v-if="stats.avg_score != null">站内均分 {{ stats.avg_score }}</span>
        <span>{{ stats.review_count }} 条短评</span>
      </div>
    </div>

    <ReviewForm
      v-if="loggedIn"
      :score="userScore"
      :initial-content="formContent"
      :initial-spoiler="formSpoiler"
      :submitting="submitting"
      @submit="onSubmit"
    />
    <p v-else class="login-hint">
      <router-link to="/login">登录</router-link> 后即可评分或发表短评
    </p>

    <p v-if="error" class="message-error" role="alert">{{ error }}</p>

    <div class="sort-bar">
      <button
        type="button"
        class="sort-btn"
        :class="{ active: sort === 'latest' }"
        @click="sort = 'latest'"
      >
        最新
      </button>
      <button
        type="button"
        class="sort-btn"
        :class="{ active: sort === 'hot' }"
        @click="sort = 'hot'"
      >
        最热
      </button>
    </div>

    <div v-if="loading" class="loading-hint">加载评论中…</div>
    <div v-else-if="items.length" class="review-list">
      <ReviewCard
        v-for="r in items"
        :key="r.id"
        :review="r"
        :editable="loggedIn && myReview?.id === r.id"
        show-replies
        @like="onLike"
        @delete="onDelete"
      />
    </div>
    <p v-else class="empty-hint">还没有短评，来写第一条吧</p>
  </section>
</template>

<style scoped>
.section-header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-sm);
  margin-bottom: var(--space-md);
}

.stats-line {
  display: flex;
  gap: var(--space-md);
  font-size: var(--text-label);
  color: var(--color-muted);
}

.login-hint {
  margin: 0 0 var(--space-md);
  color: var(--color-muted);
  font-size: var(--text-label);
}

.sort-bar {
  display: flex;
  gap: var(--space-xs);
  margin: var(--space-md) 0;
}

.sort-btn {
  border: 1px solid var(--color-border);
  background: transparent;
  color: var(--color-muted);
  font-size: 0.75rem;
  padding: 4px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.sort-btn.active {
  border-color: var(--color-primary);
  color: var(--color-primary);
  background: rgba(30, 64, 175, 0.06);
}

.review-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.loading-hint,
.empty-hint {
  color: var(--color-muted);
  font-size: var(--text-label);
  margin: 0;
}
</style>
