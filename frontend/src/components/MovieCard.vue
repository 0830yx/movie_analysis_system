<script setup>
import { computed } from 'vue'
import { posterUrl } from '../utils/poster.js'

const props = defineProps({
  movie: { type: Object, required: true },
  showUserScore: { type: Boolean, default: false },
})

const target = computed(() => {
  const id = Number(props.movie?.id)
  return Number.isFinite(id) && id > 0 ? `/movies/${id}` : null
})

const ratingText = computed(() => {
  const score = Number(props.movie?.vote_average)
  return Number.isFinite(score) ? score.toFixed(1) : '—'
})

const userScoreText = computed(() => {
  const score = Number(props.movie?.user_score)
  return Number.isFinite(score) ? score.toFixed(1) : null
})
</script>

<template>
  <router-link v-if="target" :to="target" class="card">
    <div class="poster-wrap">
      <img
        v-if="movie.poster_url"
        :src="posterUrl(movie.poster_url, 'w185')"
        :alt="`${movie.title} 海报`"
        loading="lazy"
        width="300"
        height="450"
      />
      <div v-else class="no-poster" aria-hidden="true">{{ movie.title?.[0] }}</div>
      <span class="poster-shine" aria-hidden="true" />
      <span class="rating" aria-label="评分">{{ ratingText }}</span>
      <span v-if="showUserScore && userScoreText" class="user-rating" aria-label="我的评分">
        我 {{ userScoreText }}
      </span>
    </div>
    <div class="info">
      <h3>{{ movie.title }}</h3>
      <p class="meta">
        <span v-if="movie.release_date">{{ movie.release_date.slice(0, 4) }}</span>
        <span v-if="movie.original_language"> · {{ movie.original_language.toUpperCase() }}</span>
      </p>
    </div>
  </router-link>
  <div v-else class="card card-disabled" aria-disabled="true">
    <div class="poster-wrap">
      <div class="no-poster" aria-hidden="true">{{ movie.title?.[0] }}</div>
    </div>
    <div class="info">
      <h3>{{ movie.title || '未知电影' }}</h3>
    </div>
  </div>
</template>

<style scoped>
.card {
  display: block;
  text-decoration: none;
  color: inherit;
  background: var(--color-surface);
  border-radius: var(--radius-md);
  overflow: hidden;
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  cursor: pointer;
  transition:
    box-shadow var(--dur-hover, 0.22s) var(--ease-out-expo, ease),
    border-color var(--transition),
    transform var(--dur-hover, 0.22s) var(--ease-out-expo, ease);
}

.card:hover {
  box-shadow: var(--shadow-lg);
  border-color: var(--color-secondary);
  transform: translateY(-6px);
}

.card:focus-visible {
  outline: 2px solid var(--color-border-focus);
  outline-offset: 2px;
}

.poster-wrap {
  position: relative;
  aspect-ratio: 2/3;
  background: var(--color-surface-muted);
  overflow: hidden;
}

.poster-wrap img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.45s var(--ease-out-expo, ease);
}

.card:hover .poster-wrap img {
  transform: scale(1.06);
}

.poster-shine {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    105deg,
    transparent 42%,
    rgba(255, 255, 255, 0.35) 50%,
    transparent 58%
  );
  transform: translateX(-100%);
  transition: transform 0.55s var(--ease-out-expo, ease);
  pointer-events: none;
}

.card:hover .poster-shine {
  transform: translateX(100%);
}

.no-poster {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-heading);
  font-size: 2rem;
  color: var(--color-muted);
}

.rating {
  position: absolute;
  top: var(--space-sm);
  right: var(--space-sm);
  background: var(--color-cta);
  color: #fff;
  font-family: var(--font-heading);
  font-size: 0.6875rem;
  font-weight: 600;
  padding: 3px 7px;
  border-radius: var(--radius-sm);
  transition: transform 0.3s var(--ease-out-back, ease);
  z-index: 1;
  pointer-events: none;
}

.card:hover .rating {
  transform: scale(1.08);
}

.user-rating {
  position: absolute;
  top: var(--space-sm);
  left: var(--space-sm);
  background: var(--color-primary);
  color: #fff;
  font-family: var(--font-heading);
  font-size: 0.625rem;
  font-weight: 600;
  padding: 3px 7px;
  border-radius: var(--radius-sm);
  z-index: 1;
  pointer-events: none;
}

.info { padding: var(--space-sm) var(--space-sm) var(--space-md); }

.info h3 {
  margin: 0 0 4px;
  font-size: var(--text-label);
  font-weight: 600;
  line-height: 1.35;
  color: var(--color-ink);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  transition: color var(--dur-hover, 0.22s) ease;
}

.card:hover .info h3 {
  color: var(--color-primary);
}

.card-disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.meta {
  margin: 0;
  font-size: 0.6875rem;
  color: var(--color-muted);
}

@media (prefers-reduced-motion: reduce) {
  .card:hover {
    transform: none;
  }
  .card:hover .poster-wrap img {
    transform: none;
  }
}
</style>
