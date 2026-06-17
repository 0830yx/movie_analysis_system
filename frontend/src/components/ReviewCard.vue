<script setup>
import { onMounted, ref, watch } from 'vue'
import { reviews } from '../api'

const props = defineProps({
  review: { type: Object, required: true },
  editable: { type: Boolean, default: false },
  plain: { type: Boolean, default: false },
  showReplies: { type: Boolean, default: false },
})

const emit = defineEmits(['like', 'delete'])

const spoilerRevealed = ref(!props.review.has_spoiler)
const replies = ref([])
const showReplyForm = ref(false)
const replyText = ref('')
const replyLoading = ref(false)
const repliesOpen = ref(false)
const loggedIn = ref(!!localStorage.getItem('token'))

function formatDate(value) {
  if (!value) return ''
  return value.slice(0, 16).replace('T', ' ')
}

function formatScore(value) {
  const score = Number(value)
  return Number.isFinite(score) ? score.toFixed(1) : '—'
}

async function loadReplies() {
  if (!props.showReplies) return
  try {
    const { data } = await reviews.replies(props.review.id)
    replies.value = data.items || []
  } catch {
    replies.value = []
  }
}

async function toggleReplies() {
  repliesOpen.value = !repliesOpen.value
  if (repliesOpen.value && !replies.value.length) {
    await loadReplies()
  }
}

async function submitReply() {
  if (!loggedIn.value || !replyText.value.trim()) return
  replyLoading.value = true
  try {
    const { data } = await reviews.reply(props.review.id, replyText.value.trim())
    replies.value.push(data.reply)
    replyText.value = ''
    showReplyForm.value = false
    repliesOpen.value = true
    props.review.reply_count = (props.review.reply_count || 0) + 1
  } finally {
    replyLoading.value = false
  }
}

watch(
  () => props.review.id,
  () => {
    replies.value = []
    repliesOpen.value = false
    if (props.showReplies && props.review.reply_count > 0) {
      loadReplies()
      repliesOpen.value = true
    }
  },
  { immediate: true },
)

onMounted(() => {
  loggedIn.value = !!localStorage.getItem('token')
})
</script>

<template>
  <article class="review-card" :class="{ 'surface-card': !plain }">
    <header class="review-head">
      <div class="author">
        <router-link :to="`/users/${review.author?.id}`" class="author-link">
          <span class="avatar" aria-hidden="true">{{ review.author?.initial || '?' }}</span>
          <div>
            <strong class="name">{{ review.author?.nickname || review.author?.username }}</strong>
            <time class="time" :datetime="review.created_at">{{ formatDate(review.created_at) }}</time>
          </div>
        </router-link>
      </div>
      <span v-if="review.score != null" class="score-badge">{{ formatScore(review.score) }}</span>
    </header>

    <div v-if="review.has_spoiler && !spoilerRevealed" class="spoiler-mask">
      <p>此评论含剧透</p>
      <button type="button" class="btn btn-ghost btn-sm" @click="spoilerRevealed = true">展开查看</button>
    </div>
    <p v-else class="content">{{ review.content }}</p>

    <footer class="review-foot">
      <button
        type="button"
        class="like-btn"
        :class="{ active: review.liked }"
        @click="emit('like', review)"
      >
        {{ review.liked ? '已赞' : '点赞' }} · {{ review.like_count || 0 }}
      </button>
      <button v-if="showReplies" type="button" class="like-btn" @click="toggleReplies">
        回复 · {{ review.reply_count || replies.length || 0 }}
      </button>
      <button
        v-if="editable"
        type="button"
        class="btn btn-ghost btn-sm danger"
        @click="emit('delete', review)"
      >
        删除
      </button>
    </footer>

    <div v-if="showReplies && repliesOpen" class="replies">
      <div v-for="r in replies" :key="r.id" class="reply-item">
        <router-link :to="`/users/${r.author.id}`" class="reply-author">
          {{ r.author.nickname || r.author.username }}
        </router-link>
        <span class="reply-time">{{ formatDate(r.created_at) }}</span>
        <p class="reply-content">{{ r.content }}</p>
      </div>
      <div v-if="loggedIn" class="reply-form">
        <button
          v-if="!showReplyForm"
          type="button"
          class="btn btn-ghost btn-sm"
          @click="showReplyForm = true"
        >
          写回复
        </button>
        <template v-else>
          <textarea v-model="replyText" rows="2" maxlength="200" placeholder="写下你的回复…" />
          <div class="reply-actions">
            <button type="button" class="btn btn-primary btn-sm" :disabled="replyLoading" @click="submitReply">
              发送
            </button>
            <button type="button" class="btn btn-ghost btn-sm" @click="showReplyForm = false">取消</button>
          </div>
        </template>
      </div>
    </div>
  </article>
</template>

<style scoped>
.review-card.surface-card {
  padding: var(--space-md);
}

.review-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  margin-bottom: var(--space-sm);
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
  font-family: var(--font-heading);
  font-weight: 600;
  font-size: 0.875rem;
  flex-shrink: 0;
}

.name {
  display: block;
  font-size: var(--text-label);
  color: var(--color-ink);
}

.time {
  display: block;
  font-size: 0.6875rem;
  color: var(--color-muted);
  margin-top: 2px;
}

.score-badge {
  background: var(--color-cta);
  color: #fff;
  font-family: var(--font-heading);
  font-size: 0.75rem;
  font-weight: 600;
  padding: 4px 8px;
  border-radius: var(--radius-sm);
  flex-shrink: 0;
}

.content {
  margin: 0 0 var(--space-md);
  line-height: 1.6;
  color: var(--color-ink);
  white-space: pre-wrap;
  word-break: break-word;
}

.spoiler-mask {
  background: var(--color-surface-muted);
  border: 1px dashed var(--color-border);
  border-radius: var(--radius-sm);
  padding: var(--space-md);
  text-align: center;
  margin-bottom: var(--space-md);
}

.spoiler-mask p {
  margin: 0 0 var(--space-sm);
  color: var(--color-muted);
  font-size: var(--text-label);
}

.review-foot {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-sm);
}

.like-btn {
  border: 1px solid var(--color-border);
  background: transparent;
  color: var(--color-muted);
  font-size: 0.75rem;
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: border-color 0.2s, color 0.2s;
}

.like-btn:hover,
.like-btn.active {
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.replies {
  margin-top: var(--space-md);
  padding-top: var(--space-md);
  border-top: 1px solid var(--color-border);
}

.reply-item {
  margin-bottom: var(--space-sm);
  padding-left: var(--space-md);
  border-left: 2px solid var(--color-border);
}

.reply-author {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--color-primary);
  text-decoration: none;
  margin-right: var(--space-sm);
}

.reply-time {
  font-size: 0.6875rem;
  color: var(--color-muted);
}

.reply-content {
  margin: 4px 0 0;
  font-size: var(--text-label);
  color: var(--color-ink);
  line-height: 1.5;
}

.reply-form textarea {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  padding: var(--space-sm);
  font: inherit;
  margin-bottom: var(--space-sm);
}

.reply-actions {
  display: flex;
  gap: var(--space-sm);
}

.btn-sm {
  font-size: 0.75rem;
  padding: 4px 10px;
}

.danger {
  color: #dc2626;
}
</style>
