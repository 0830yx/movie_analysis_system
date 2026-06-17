/** TMDB 海报尺寸：列表用 w185/w342，详情 w342 即可 */
export function posterUrl(url, size = 'w342') {
  if (!url) return ''
  return url.replace(/\/t\/p\/w\d+/, `/t/p/${size}`)
}
