<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { auth } from '../api'
import { formatApiError } from '../utils/apiError.js'
import { notifyAuthChanged } from '../utils/authEvents.js'

const router = useRouter()
const form = ref({ username: '', password: '' })
const error = ref('')

async function submit() {
  error.value = ''
  try {
    const { data } = await auth.login(form.value)
    localStorage.setItem('token', data.access_token)
    notifyAuthChanged()
    await router.replace('/')
  } catch (e) {
    error.value = formatApiError(e, '登录失败，请检查用户名和密码')
  }
}
</script>

<template>
  <div class="page auth-page">
    <div class="surface-card auth-card">
      <h1 class="page-title">登录</h1>
      <p class="page-desc">登录后可收藏、评分并获取个性化推荐。</p>
      <form @submit.prevent="submit">
        <label class="field">
          <span>用户名</span>
          <input v-model="form.username" class="input" required autocomplete="username" />
        </label>
        <label class="field">
          <span>密码</span>
          <input v-model="form.password" class="input" type="password" required autocomplete="current-password" />
        </label>
        <button type="submit" class="btn btn-primary btn-block">登录</button>
        <p v-if="error" class="message-error" role="alert">{{ error }}</p>
      </form>
      <p class="hint">演示账号：admin / admin123</p>
      <router-link to="/register">没有账号？注册</router-link>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding-top: var(--space-2xl);
}
.auth-card { width: 100%; max-width: 400px; }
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
.btn-block { width: 100%; margin-top: var(--space-sm); }
.hint { font-size: var(--text-label); color: var(--color-muted); margin: var(--space-md) 0; }
</style>
