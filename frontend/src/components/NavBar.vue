<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { auth } from '../api'
import { AUTH_CHANGED } from '../utils/authEvents.js'
import { openAiPanel } from '../composables/useAiFloat.js'

const router = useRouter()
const route = useRoute()
const user = ref(null)

const isLoggedIn = computed(() => !!user.value)

const links = [
  { to: '/', label: '首页' },
  { to: '/movies', label: '电影库' },
  { to: '/analytics', label: '数据洞察' },
  { to: '/recommend', label: '推荐' },
  { to: '/feed', label: '动态' },
  { action: 'ai', label: 'AI 助手' },
]

async function loadUser() {
  if (!localStorage.getItem('token')) {
    user.value = null
    return
  }
  try {
    const { data } = await auth.me()
    user.value = data
  } catch {
    localStorage.removeItem('token')
    user.value = null
  }
}

function logout() {
  localStorage.removeItem('token')
  user.value = null
  router.push('/login')
}

onMounted(() => {
  loadUser()
  window.addEventListener(AUTH_CHANGED, loadUser)
})
onUnmounted(() => {
  window.removeEventListener(AUTH_CHANGED, loadUser)
})
defineExpose({ loadUser })
</script>

<template>
  <header class="nav nav-enter">
    <div class="nav-inner">
      <router-link to="/" class="brand">
        <span class="brand-icon" aria-hidden="true">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="2" y="4" width="20" height="16" rx="2" />
            <path d="M10 9l6 3-6 3V9z" fill="currentColor" stroke="none" />
          </svg>
        </span>
        <span>
          <span class="brand-name">CineInsight</span>
          <span class="brand-sub">影视推荐与分析</span>
        </span>
      </router-link>

      <nav class="links" aria-label="主导航">
        <template v-for="link in links" :key="link.label">
          <button
            v-if="link.action === 'ai'"
            type="button"
            class="nav-link"
            @click="openAiPanel"
          >
            {{ link.label }}
          </button>
          <router-link
            v-else
            :to="link.to"
            class="nav-link"
            :class="{ active: route.path === link.to || (link.to !== '/' && route.path.startsWith(link.to)) }"
          >
            {{ link.label }}
          </router-link>
        </template>
        <router-link
          v-if="user?.is_admin"
          to="/admin"
          class="nav-link"
          :class="{ active: route.path === '/admin' }"
        >
          管理
        </router-link>
      </nav>

      <div class="auth">
        <template v-if="isLoggedIn">
          <router-link to="/profile" class="user-chip">{{ user.nickname || user.username }}</router-link>
          <router-link v-if="user?.id" :to="`/users/${user.id}`" class="btn btn-ghost btn-sm">主页</router-link>
          <button type="button" class="btn btn-ghost btn-sm" @click="logout">退出</button>
        </template>
        <template v-else>
          <router-link to="/login" class="nav-link">登录</router-link>
          <router-link to="/register" class="btn btn-primary btn-sm">注册</router-link>
        </template>
      </div>
    </div>
  </header>
</template>

<style scoped>
.nav {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
}

.nav-inner {
  max-width: var(--content-max);
  margin: 0 auto;
  padding: 0 var(--space-lg);
  height: var(--nav-height);
  display: flex;
  align-items: center;
  gap: var(--space-lg);
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  text-decoration: none;
  color: var(--color-ink);
  flex-shrink: 0;
  cursor: pointer;
}

.brand-icon {
  display: flex;
  color: var(--color-primary);
}

.brand-name {
  display: block;
  font-family: var(--font-heading);
  font-size: 1rem;
  font-weight: 600;
  line-height: 1.2;
}

.brand-sub {
  display: block;
  font-size: 0.6875rem;
  color: var(--color-muted);
}

.links {
  display: flex;
  gap: var(--space-xs);
  flex: 1;
  overflow-x: auto;
}

.nav-link {
  color: var(--color-muted);
  text-decoration: none;
  font-size: var(--text-label);
  font-weight: 500;
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  white-space: nowrap;
  cursor: pointer;
  transition: color var(--transition), background var(--transition);
  border: none;
  background: transparent;
  font-family: inherit;
}

.nav-link:hover {
  color: var(--color-ink);
  background: var(--color-surface-muted);
}

.nav-link.active {
  color: var(--color-primary);
  background: #eff6ff;
  font-weight: 600;
}

.auth {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-shrink: 0;
}

.user-chip {
  font-size: var(--text-label);
  color: var(--color-ink);
  padding: 6px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: pointer;
  transition: border-color var(--transition);
}
.user-chip:hover { border-color: var(--color-secondary); }

.btn-sm {
  padding: 6px 14px;
  font-size: 0.75rem;
}

@media (max-width: 900px) {
  .links { display: none; }
  .brand-sub { display: none; }
}
</style>
