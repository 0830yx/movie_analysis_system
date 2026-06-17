import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export default api

export const auth = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
}

export const movies = {
  list: (params) => api.get('/movies', { params }),
  get: (id) => api.get(`/movies/${id}`),
  genres: () => api.get('/movies/genres'),
}

export const recommend = {
  home: () => api.get('/recommend/home'),
  popular: (limit = 12) => api.get('/recommend/popular', { params: { limit } }),
  similar: (id, params) => api.get(`/recommend/similar/${id}`, { params }),
  personal: (limit = 12) => api.get('/recommend/personal', { params: { limit } }),
}

export const analytics = {
  charts: () => api.get('/analytics/charts'),
  chart: (name) => api.get(`/analytics/charts/${name}`),
  summary: () => api.get('/analytics/summary'),
}

export const reviews = {
  stats: (movieId) => api.get(`/movies/${movieId}/review-stats`),
  list: (movieId, params) => api.get(`/movies/${movieId}/reviews`, { params }),
  mine: (movieId) => api.get(`/movies/${movieId}/reviews/me`),
  submit: (movieId, data) => api.post(`/movies/${movieId}/reviews`, data),
  remove: (id) => api.delete(`/reviews/${id}`),
  toggleLike: (id) => api.post(`/reviews/${id}/like`),
  myReviews: (params) => api.get('/users/reviews', { params }),
  userReviews: (userId, params) => api.get(`/users/${userId}/published-reviews`, { params }),
  replies: (reviewId) => api.get(`/reviews/${reviewId}/replies`),
  reply: (reviewId, content) => api.post(`/reviews/${reviewId}/replies`, { content }),
  removeReply: (id) => api.delete(`/replies/${id}`),
}

export const social = {
  profile: (userId) => api.get(`/users/${userId}/profile`),
  follow: (userId) => api.post(`/users/${userId}/follow`),
  unfollow: (userId) => api.delete(`/users/${userId}/follow`),
  feed: (params) => api.get('/feed', { params }),
}

export const watchlists = {
  list: (params) => api.get('/watchlists', { params }),
  userLists: (userId) => api.get(`/watchlists/user/${userId}`),
  get: (id) => api.get(`/watchlists/${id}`),
  create: (data) => api.post('/watchlists', data),
  update: (id, data) => api.put(`/watchlists/${id}`, data),
  remove: (id) => api.delete(`/watchlists/${id}`),
  addMovie: (id, movieId, note = '') => api.post(`/watchlists/${id}/movies/${movieId}`, { note }),
  removeMovie: (id, movieId) => api.delete(`/watchlists/${id}/movies/${movieId}`),
  save: (id) => api.post(`/watchlists/${id}/save`),
  unsave: (id) => api.delete(`/watchlists/${id}/save`),
}

export const users = {
  favorites: () => api.get('/users/favorites'),
  addFavorite: (id) => api.post(`/users/favorites/${id}`),
  removeFavorite: (id) => api.delete(`/users/favorites/${id}`),
  checkFavorite: (id) => api.get(`/users/favorites/check/${id}`),
  rate: (data) => api.post('/users/ratings', data),
  ratings: () => api.get('/users/ratings'),
  profileStats: () => api.get('/users/profile/stats'),
  history: () => api.get('/users/history'),
  updateProfile: (data) => api.put('/users/profile', data),
}

export const chat = {
  config: () => api.get('/chat/config'),
  send: (message, history = []) => api.post('/chat', { message, history }),
  history: () => api.get('/chat/history'),
  clearHistory: () => api.delete('/chat/history'),
}

export const admin = {
  stats: () => api.get('/admin/stats'),
  users: () => api.get('/admin/users'),
  pipeline: (count = 5000) => api.post('/admin/pipeline', null, { params: { count } }),
}
