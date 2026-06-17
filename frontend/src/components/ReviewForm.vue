<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  score: { type: Number, default: 7 },
  initialContent: { type: String, default: '' },
  initialSpoiler: { type: Boolean, default: false },
  submitting: { type: Boolean, default: false },
})

const emit = defineEmits(['submit'])

const content = ref(props.initialContent)
const hasSpoiler = ref(props.initialSpoiler)

watch(
  () => [props.initialContent, props.initialSpoiler],
  ([c, sp]) => {
    content.value = c
    hasSpoiler.value = sp
  },
)

function onSubmit() {
  emit('submit', {
    content: content.value.trim(),
    has_spoiler: hasSpoiler.value,
  })
}
</script>

<template>
  <form class="review-form surface-card" @submit.prevent="onSubmit">
    <h3 class="form-title">写短评 <span class="optional">（可选）</span></h3>
    <p class="score-hint">当前评分 {{ score }} 分 · 可在上方滑块修改后单独提交</p>
    <label class="field">
      <span>短评内容</span>
      <textarea
        v-model="content"
        rows="4"
        maxlength="500"
        placeholder="想分享更多感受时再填写…"
      />
      <span class="hint">{{ content.length }}/500</span>
    </label>
    <label class="checkbox">
      <input v-model="hasSpoiler" type="checkbox" />
      <span>含剧透（默认折叠展示）</span>
    </label>
    <button type="submit" class="btn btn-primary" :disabled="submitting || content.trim().length < 2">
      {{ submitting ? '发布中…' : '发布短评' }}
    </button>
  </form>
</template>

<style scoped>
.review-form {
  padding: var(--space-md);
}

.form-title {
  margin: 0 0 var(--space-xs);
  font-size: 1rem;
  color: var(--color-ink);
}

.optional {
  font-size: 0.875rem;
  font-weight: 400;
  color: var(--color-muted);
}

.score-hint {
  margin: 0 0 var(--space-md);
  font-size: 0.75rem;
  color: var(--color-muted);
}

.field {
  display: block;
  margin-bottom: var(--space-md);
}

.field > span {
  display: block;
  font-size: var(--text-label);
  color: var(--color-muted);
  margin-bottom: var(--space-xs);
}

textarea {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  padding: var(--space-sm);
  font: inherit;
  resize: vertical;
  min-height: 96px;
  background: var(--color-surface);
  color: var(--color-ink);
}

textarea:focus {
  outline: 2px solid var(--color-border-focus);
  outline-offset: 1px;
}

.hint {
  display: block;
  text-align: right;
  font-size: 0.6875rem;
  color: var(--color-muted);
  margin-top: 4px;
}

.checkbox {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-label);
  color: var(--color-muted);
  margin-bottom: var(--space-md);
  cursor: pointer;
}
</style>
