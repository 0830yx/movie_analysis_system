const STORAGE_KEY = 'cineinsight_chat_v1'
export const MAX_CHAT_ROUNDS = 8

function normalizeMessage(raw) {
  if (!raw || typeof raw !== 'object') return null
  const role = raw.role
  const text = (raw.text || raw.content || '').trim()
  if (!text || (role !== 'user' && role !== 'assistant')) return null
  return {
    role,
    text,
    source: raw.source || null,
    model: raw.model || null,
    toolsUsed: Array.isArray(raw.toolsUsed) ? raw.toolsUsed : raw.tools_used || [],
    movies: Array.isArray(raw.movies) ? raw.movies : [],
    suggestions: Array.isArray(raw.suggestions) ? raw.suggestions : [],
    isWelcome: !!raw.isWelcome,
  }
}

export function loadChatMessages() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.map(normalizeMessage).filter(Boolean)
  } catch {
    return []
  }
}

export function saveChatMessages(messages) {
  const toSave = messages
    .filter((m) => !m.isWelcome && m.text)
    .slice(-MAX_CHAT_ROUNDS * 2)
    .map((m) => ({
      role: m.role,
      text: m.text,
      source: m.source,
      model: m.model,
      toolsUsed: m.toolsUsed || [],
      movies: m.movies || [],
      suggestions: m.suggestions || [],
    }))
  localStorage.setItem(STORAGE_KEY, JSON.stringify(toSave))
}

export function clearChatMessages() {
  localStorage.removeItem(STORAGE_KEY)
}

/** 将正文中的《片名》替换为可点击片段（需匹配 movies 列表） */
export function splitMessageParts(text, movies = []) {
  if (!text) return [{ type: 'text', value: '' }]
  if (!movies?.length) return [{ type: 'text', value: text }]

  const byTitle = new Map(
    [...movies]
      .filter((m) => m?.title && m?.id)
      .sort((a, b) => b.title.length - a.title.length)
      .map((m) => [m.title, m]),
  )

  const parts = []
  let i = 0
  while (i < text.length) {
    const open = text.indexOf('《', i)
    if (open === -1) {
      parts.push({ type: 'text', value: text.slice(i) })
      break
    }
    if (open > i) {
      parts.push({ type: 'text', value: text.slice(i, open) })
    }
    const close = text.indexOf('》', open + 1)
    if (close === -1) {
      parts.push({ type: 'text', value: text.slice(open) })
      break
    }
    const title = text.slice(open + 1, close)
    const movie = byTitle.get(title)
    if (movie) {
      parts.push({ type: 'link', title, id: movie.id })
    } else {
      parts.push({ type: 'text', value: text.slice(open, close + 1) })
    }
    i = close + 1
  }
  return parts.length ? parts : [{ type: 'text', value: text }]
}
