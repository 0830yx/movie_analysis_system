<script setup>
import { splitMessageParts } from '../utils/chatStorage.js'
import { useChatAssistant } from '../composables/useChatAssistant.js'

const {
  input,
  messages,
  loading,
  streamStatus,
  chatBox,
  aiConfig,
  favoriteIds,
  ratingBusy,
  isLoggedIn,
  hasUserMessages,
  persistHint,
  CHAT_HINTS,
  clearHistory,
  toggleFavorite,
  rateMovie,
  send,
} = useChatAssistant()

function messageParts(m) {
  return splitMessageParts(m.text, m.movies)
}

function isFav(id) {
  return favoriteIds.value.has(id)
}
</script>

<template>
  <div class="chat-panel">
    <div class="panel-toolbar">
      <span :class="['ai-badge', aiConfig.enabled ? 'on' : 'off']">
        {{ aiConfig.enabled ? `${aiConfig.provider} · ${aiConfig.model}` : '本地规则' }}
      </span>
      <span v-if="persistHint" class="persist-hint">{{ persistHint }}</span>
      <button
        v-if="hasUserMessages"
        type="button"
        class="toolbar-btn"
        :disabled="loading"
        @click="clearHistory"
      >
        清空
      </button>
    </div>

    <div ref="chatBox" class="chat-box" role="log" aria-live="polite">
      <div v-for="(m, i) in messages" :key="i" :class="['msg', m.role]">
        <span class="role-label">{{ m.role === 'user' ? '你' : '助手' }}</span>

        <div v-if="m.role === 'assistant' && m.movies?.length" class="msg-content">
          <template v-for="(part, pi) in messageParts(m)" :key="pi">
            <span v-if="part.type === 'text'">{{ part.value }}</span>
            <router-link v-else :to="`/movies/${part.id}`" class="movie-inline-link">《{{ part.title }}》</router-link>
          </template>
        </div>
        <pre v-else>{{ m.text }}<span v-if="m.source === 'streaming' && loading" class="cursor">▍</span></pre>

        <div v-if="m.role === 'assistant' && m.movies?.length" class="movie-links">
          <div v-for="mv in m.movies" :key="mv.id" class="movie-chip-wrap">
            <router-link :to="`/movies/${mv.id}`" class="movie-chip">
              <span class="chip-title">{{ mv.title }}</span>
              <span v-if="mv.year || mv.vote_average != null" class="chip-meta">
                {{ [mv.year, mv.vote_average != null ? `${mv.vote_average} 分` : ''].filter(Boolean).join(' · ') }}
              </span>
            </router-link>
            <div class="chip-actions">
              <button
                type="button"
                class="chip-btn"
                :class="{ active: isFav(mv.id) }"
                :disabled="ratingBusy === `fav-${mv.id}`"
                @click.prevent="toggleFavorite(mv)"
              >
                {{ isFav(mv.id) ? '★' : '☆' }}
              </button>
              <template v-if="isLoggedIn">
                <button
                  v-for="s in [6, 8, 10]"
                  :key="s"
                  type="button"
                  class="chip-btn rate"
                  :class="{ active: mv.userScore === s }"
                  :disabled="ratingBusy === `rate-${mv.id}`"
                  @click.prevent="rateMovie(mv, s)"
                >
                  {{ s }}
                </button>
              </template>
            </div>
          </div>
        </div>

        <div v-if="m.role === 'assistant' && m.suggestions?.length && m.source !== 'streaming'" class="follow-ups">
          <button
            v-for="(s, si) in m.suggestions"
            :key="si"
            type="button"
            class="follow-btn"
            :disabled="loading"
            @click="send(s)"
          >
            {{ s }}
          </button>
        </div>
      </div>

      <div v-if="loading && streamStatus && !messages.some(m => m.source === 'streaming' && m.text)" class="msg assistant">
        <pre class="typing">{{ streamStatus }}</pre>
      </div>
    </div>

    <form class="input-row" @submit.prevent="send()">
      <input
        v-model="input"
        class="input"
        type="text"
        placeholder="问电影、要推荐…"
        aria-label="输入问题"
        :disabled="loading"
      />
      <button type="submit" class="btn btn-primary btn-sm" :disabled="loading || !input.trim()">发送</button>
    </form>

    <div class="hints">
      <button
        v-for="h in CHAT_HINTS"
        :key="h.label"
        type="button"
        class="hint-btn"
        :disabled="loading"
        @click="send(h.text)"
      >
        {{ h.label }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.panel-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--color-border);
  margin-bottom: 8px;
}

.persist-hint {
  font-size: 0.625rem;
  color: var(--color-muted);
  flex: 1;
}

.toolbar-btn {
  font-size: 0.6875rem;
  padding: 2px 8px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-muted);
  cursor: pointer;
}

.ai-badge {
  font-size: 0.625rem;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
}

.ai-badge.on {
  color: var(--color-primary);
  background: color-mix(in srgb, var(--color-primary) 8%, transparent);
}

.ai-badge.off { color: var(--color-muted); }

.chat-box {
  flex: 1;
  overflow-y: auto;
  padding: 4px 2px;
  scroll-behavior: smooth;
  min-height: 0;
}

.msg { margin-bottom: 12px; }

.role-label {
  display: block;
  font-size: 0.625rem;
  font-weight: 600;
  color: var(--color-muted);
  margin-bottom: 2px;
}

.msg.user pre {
  background: var(--color-surface-muted);
  border-radius: var(--radius-sm);
}

.msg pre,
.msg-content {
  margin: 0;
  padding: 6px 8px;
  white-space: pre-wrap;
  font-family: inherit;
  font-size: 0.8125rem;
  line-height: 1.5;
}

.cursor { animation: blink 1s step-end infinite; color: var(--color-primary); }
@keyframes blink { 50% { opacity: 0; } }

.movie-inline-link {
  color: var(--color-primary);
  font-weight: 600;
  text-decoration: none;
}

.movie-links {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}

.movie-chip-wrap { max-width: 160px; }

.movie-chip {
  display: block;
  padding: 6px 8px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
  background: var(--color-surface-muted);
  text-decoration: none;
  color: var(--color-ink);
  font-size: 0.75rem;
}

.chip-title { font-weight: 600; display: block; }
.chip-meta { font-size: 0.625rem; color: var(--color-muted); }

.chip-actions { display: flex; gap: 3px; margin-top: 4px; }

.chip-btn {
  font-size: 0.625rem;
  padding: 2px 6px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: var(--color-surface);
  cursor: pointer;
}

.chip-btn.active { color: var(--color-primary); border-color: var(--color-primary); }

.follow-ups { display: flex; flex-direction: column; gap: 4px; margin-top: 6px; }

.follow-btn {
  text-align: left;
  font-size: 0.6875rem;
  padding: 4px 8px;
  border: 1px dashed var(--color-border);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-primary);
  cursor: pointer;
}

.typing { color: var(--color-muted); font-style: italic; font-size: 0.8125rem; }

.input-row {
  display: flex;
  gap: 6px;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid var(--color-border);
}

.input-row .input {
  flex: 1;
  font-size: 0.8125rem;
  padding: 8px 10px;
}

.hints {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 6px;
}

.hint-btn {
  font-size: 0.6875rem;
  padding: 3px 8px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
  background: var(--color-surface-muted);
  color: var(--color-muted);
  cursor: pointer;
}

.hint-btn:hover:not(:disabled) {
  border-color: var(--color-primary);
  color: var(--color-primary);
}
</style>
