import { computed, nextTick, ref, watch } from 'vue'
import { chat, users } from '../api'
import { formatApiError } from '../utils/apiError.js'
import { streamChat } from '../utils/chatStream.js'
import {
  clearChatMessages,
  loadChatMessages,
  MAX_CHAT_ROUNDS,
  saveChatMessages,
} from '../utils/chatStorage.js'
import { AUTH_CHANGED } from '../utils/authEvents.js'

const input = ref('')
const messages = ref([])
const loading = ref(false)
const streamStatus = ref('')
const chatBox = ref(null)
const aiConfig = ref({ enabled: false, model: 'deepseek-v4-flash', provider: 'DeepSeek' })
const favoriteIds = ref(new Set())
const ratingBusy = ref(null)
const initialized = ref(false)

export const CHAT_HINTS = [
  { label: '片库统计', text: '我们的片库有多少电影？平均评分是多少？' },
  { label: '科幻推荐', text: '推荐几部高评分的科幻电影，并简单介绍' },
  { label: '相似片单', text: '有没有类似《盗梦空间》的电影？' },
  { label: '热门趋势', text: '现在片库里最热门的电影有哪些？' },
]

function isLoggedInNow() {
  return !!localStorage.getItem('token')
}

const isLoggedIn = computed(() => isLoggedInNow())
const hasUserMessages = computed(() => messages.value.some((m) => !m.isWelcome))
const persistHint = computed(() => {
  if (!hasUserMessages.value) return ''
  return isLoggedIn.value
    ? `云端同步 · 最近 ${MAX_CHAT_ROUNDS} 轮`
    : `本机保存 · 登录后可云端同步`
})

const welcomeText = computed(() => {
  if (aiConfig.value.enabled) {
    return `你好，我是 CineInsight 智能电影助手（${aiConfig.value.provider} · ${aiConfig.value.model}）。我可以结合本地 TMDB 片库，帮你搜索电影、解读数据、推荐片单${isLoggedIn.value ? '，也可根据你的偏好个性化推荐' : ''}。`
  }
  return '你好，我是 CineInsight 电影助手。当前未接入 DeepSeek 大模型，使用本地规则回复。'
})

async function scrollToBottom() {
  await nextTick()
  const el = chatBox.value
  if (el) el.scrollTop = el.scrollHeight
}

watch(messages, () => {
  scrollToBottom()
  if (!isLoggedInNow()) saveChatMessages(messages.value)
}, { deep: true })

function buildHistory() {
  return messages.value
    .filter((m) => (m.role === 'user' || m.role === 'assistant') && m.text && !m.isWelcome && m.source !== 'streaming')
    .slice(0, -1)
    .slice(-12)
    .map((m) => ({ role: m.role, content: m.text }))
}

function pushWelcome() {
  messages.value = [{ role: 'assistant', text: welcomeText.value, isWelcome: true }]
}

async function loadFavorites() {
  if (!isLoggedInNow()) {
    favoriteIds.value = new Set()
    return
  }
  try {
    const { data } = await users.favorites()
    favoriteIds.value = new Set((data.items || []).map((m) => m.id))
  } catch {
    favoriteIds.value = new Set()
  }
}

async function loadMessages() {
  if (isLoggedInNow()) {
    try {
      const { data } = await chat.history()
      if (data.items?.length) {
        messages.value = data.items
        return
      }
    } catch {
      /* fallback local */
    }
  }
  const stored = loadChatMessages()
  if (stored.length) messages.value = stored
  else pushWelcome()
}

async function initChatAssistant() {
  if (initialized.value) return
  initialized.value = true
  try {
    const { data } = await chat.config()
    aiConfig.value = data
  } catch {
    aiConfig.value = { enabled: false, model: 'deepseek-v4-flash', provider: 'DeepSeek' }
  }
  await loadFavorites()
  await loadMessages()
  if (!messages.value.length) pushWelcome()

  if (typeof window !== 'undefined') {
    window.addEventListener(AUTH_CHANGED, async () => {
      await loadFavorites()
      await loadMessages()
    })
  }
}

async function clearHistory() {
  if (isLoggedInNow()) {
    try {
      await chat.clearHistory()
    } catch {
      /* ignore */
    }
  } else {
    clearChatMessages()
  }
  pushWelcome()
}

async function toggleFavorite(movie) {
  if (!isLoggedInNow()) {
    window.alert('请先登录后再收藏')
    return
  }
  const id = movie.id
  ratingBusy.value = `fav-${id}`
  try {
    if (favoriteIds.value.has(id)) {
      await users.removeFavorite(id)
      favoriteIds.value.delete(id)
    } else {
      await users.addFavorite(id)
      favoriteIds.value.add(id)
    }
    favoriteIds.value = new Set(favoriteIds.value)
  } catch (err) {
    window.alert(formatApiError(err, '收藏操作失败'))
  } finally {
    ratingBusy.value = null
  }
}

async function rateMovie(movie, score) {
  if (!isLoggedInNow()) {
    window.alert('请先登录后再评分')
    return
  }
  ratingBusy.value = `rate-${movie.id}`
  try {
    await users.rate({ movie_id: movie.id, score })
    movie.userScore = score
  } catch (err) {
    window.alert(formatApiError(err, '评分失败'))
  } finally {
    ratingBusy.value = null
  }
}

async function send(text) {
  const msg = (text || input.value).trim()
  if (!msg || loading.value) return
  messages.value.push({ role: 'user', text: msg })
  input.value = ''
  loading.value = true
  streamStatus.value = aiConfig.value.enabled ? '正在思考…' : '正在查询…'

  const assistantIdx = messages.value.length
  messages.value.push({
    role: 'assistant',
    text: '',
    source: 'streaming',
    movies: [],
    suggestions: [],
    toolsUsed: [],
  })

  try {
    await streamChat(msg, buildHistory(), (event) => {
      const current = messages.value[assistantIdx]
      if (!current) return
      if (event.type === 'status') {
        streamStatus.value = event.message
      } else if (event.type === 'token') {
        current.text += event.content
      } else if (event.type === 'done') {
        current.text = event.answer || current.text
        current.source = event.source
        current.model = event.model
        current.toolsUsed = event.tools_used || []
        current.movies = event.movies || []
        current.suggestions = event.suggestions || []
        streamStatus.value = ''
      }
    })
  } catch (err) {
    messages.value[assistantIdx] = {
      role: 'assistant',
      text: formatApiError(err, '请求失败，请确认后端服务已启动。'),
      source: 'error',
    }
  } finally {
    loading.value = false
    streamStatus.value = ''
  }
}

export function useChatAssistant() {
  return {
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
    welcomeText,
    CHAT_HINTS,
    initChatAssistant,
    clearHistory,
    toggleFavorite,
    rateMovie,
    send,
    scrollToBottom,
  }
}

export { initChatAssistant }
