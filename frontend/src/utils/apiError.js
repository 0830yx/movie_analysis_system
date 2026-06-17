const FIELD_LABELS = {
  username: '用户名',
  password: '密码',
  email: '邮箱',
  nickname: '昵称',
  favorite_genres: '喜欢的体裁',
}

const TYPE_MESSAGES = {
  string_too_short: (ctx) => `至少需要 ${ctx?.min_length ?? ''} 个字符`,
  string_too_long: (ctx) => `不能超过 ${ctx?.max_length ?? ''} 个字符`,
  value_error: () => '格式不正确',
  missing: () => '不能为空',
}

function formatValidationItem(item) {
  const field = item.loc?.slice(-1)[0]
  const label = FIELD_LABELS[field] || field || '字段'
  const type = item.type || ''
  const fn = TYPE_MESSAGES[type]
  const suffix = fn ? fn(item.ctx) : item.msg || '无效'
  if (suffix.startsWith('至少需要') || suffix.startsWith('不能超过') || suffix === '不能为空' || suffix === '格式不正确') {
    return `${label}${suffix}`
  }
  return `${label}：${suffix}`
}

/** 将 FastAPI / axios 错误转为可读中文 */
export function formatApiError(err, fallback = '请求失败') {
  const detail = err?.response?.data?.detail
  if (!detail) return fallback
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map(formatValidationItem).join('；')
  }
  if (typeof detail === 'object' && detail.msg) {
    return formatValidationItem(detail)
  }
  return fallback
}
