<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { auth, movies } from '../api'
import { formatApiError } from '../utils/apiError.js'

const router = useRouter()
const form = ref({
  username: '',
  email: '',
  password: '',
  nickname: '',
  favorite_genres: [],
})
const genreOptions = ref([])
const error = ref('')
const ok = ref(false)
const loadingGenres = ref(true)

onMounted(async () => {
  try {
    const { data } = await movies.genres()
    genreOptions.value = data.slice(0, 20)
  } finally {
    loadingGenres.value = false
  }
})

function toggleGenre(name) {
  const list = form.value.favorite_genres
  const idx = list.indexOf(name)
  if (idx >= 0) {
    list.splice(idx, 1)
  } else if (list.length < 5) {
    list.push(name)
  }
}

async function submit() {
  error.value = ''
  const username = form.value.username.trim()
  if (username.length < 3) {
    error.value = '用户名至少需要 3 个字符'
    return
  }
  if (form.value.password.length < 6) {
    error.value = '密码至少需要 6 个字符'
    return
  }
  if (form.value.favorite_genres.length < 3) {
    error.value = '请至少选择 3 个喜欢的体裁（最多 5 个）'
    return
  }
  try {
    await auth.register({ ...form.value, username })
    ok.value = true
    setTimeout(() => router.push('/login'), 1500)
  } catch (e) {
    error.value = formatApiError(e, '注册失败')
  }
}
</script>

<template>
  <div class="page auth-page">
    <div class="surface-card auth-card">
      <h1 class="page-title">注册</h1>
      <p class="page-desc">选择 3–5 个喜欢的体裁，用于冷启动个性化推荐。</p>

      <form @submit.prevent="submit">
        <label class="field">
          <span>用户名</span>
          <input
            v-model="form.username"
            class="input"
            required
            minlength="3"
            maxlength="32"
            autocomplete="username"
            placeholder="至少 3 个字符"
          />
        </label>
        <label class="field">
          <span>邮箱</span>
          <input v-model="form.email" class="input" type="email" required autocomplete="email" />
        </label>
        <label class="field">
          <span>昵称</span>
          <input v-model="form.nickname" class="input" placeholder="可选" />
        </label>
        <label class="field">
          <span>密码</span>
          <input v-model="form.password" class="input" type="password" required minlength="6" autocomplete="new-password" />
        </label>

        <fieldset class="genre-field">
          <legend>喜欢的体裁 <small>({{ form.favorite_genres.length }}/5)</small></legend>
          <p v-if="loadingGenres" class="hint">加载体裁列表…</p>
          <div v-else class="genre-chips">
            <button
              v-for="g in genreOptions"
              :key="g.name"
              type="button"
              class="chip"
              :class="{ active: form.favorite_genres.includes(g.name) }"
              @click="toggleGenre(g.name)"
            >
              {{ g.name }}
            </button>
          </div>
        </fieldset>

        <button type="submit" class="btn btn-primary btn-block">注册</button>
        <p v-if="error" class="message-error" role="alert">{{ error }}</p>
        <p v-if="ok" class="message-success">注册成功，正在跳转…</p>
      </form>
      <router-link to="/login">已有账号？登录</router-link>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  justify-content: center;
  padding-top: var(--space-2xl);
}
.auth-card {
  width: 100%;
  max-width: 480px;
}
.field {
  display: block;
  margin-bottom: var(--space-md);
}
.field span {
  display: block;
  font-size: var(--text-label);
  color: var(--color-muted);
  margin-bottom: var(--space-xs);
}
.genre-field {
  border: none;
  margin: 0 0 var(--space-lg);
  padding: 0;
}
.genre-field legend {
  font-size: var(--text-label);
  font-weight: 600;
  color: var(--color-ink);
  margin-bottom: var(--space-sm);
}
.genre-field legend small {
  font-weight: 400;
  color: var(--color-muted);
}
.genre-chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
}
.chip {
  font-family: var(--font-body);
  font-size: var(--text-label);
  padding: 6px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-muted);
  cursor: pointer;
  transition: border-color var(--transition), background var(--transition), color var(--transition);
}
.chip:hover {
  border-color: var(--color-secondary);
}
.chip.active {
  background: #eff6ff;
  border-color: var(--color-primary);
  color: var(--color-primary);
  font-weight: 600;
}
.btn-block {
  width: 100%;
}
.hint {
  font-size: var(--text-label);
  color: var(--color-muted);
  margin: 0;
}
</style>
