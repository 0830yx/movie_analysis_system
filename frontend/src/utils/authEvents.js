export const AUTH_CHANGED = 'cineinsight:auth-changed'

export function notifyAuthChanged() {
  window.dispatchEvent(new CustomEvent(AUTH_CHANGED))
}
