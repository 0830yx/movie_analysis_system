import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Movies from '../views/Movies.vue'
import MovieDetail from '../views/MovieDetail.vue'
import Analytics from '../views/Analytics.vue'
import Chat from '../views/Chat.vue'
import Recommend from '../views/Recommend.vue'
import Feed from '../views/Feed.vue'
import UserProfile from '../views/UserProfile.vue'
import WatchlistDetail from '../views/WatchlistDetail.vue'
import Login from '../views/Login.vue'
import Register from '../views/Register.vue'
import Profile from '../views/Profile.vue'
import Admin from '../views/Admin.vue'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior() {
    return { top: 0 }
  },
  routes: [
    { path: '/', name: 'home', component: Home },
    { path: '/movies', name: 'movies', component: Movies },
    { path: '/movies/:id', name: 'movie-detail', component: MovieDetail },
    { path: '/analytics', component: Analytics },
    { path: '/chat', component: Chat },
    { path: '/recommend', component: Recommend },
    { path: '/feed', component: Feed, meta: { requiresAuth: true } },
    { path: '/users/:id', name: 'user-profile', component: UserProfile },
    { path: '/watchlists/:id', name: 'watchlist', component: WatchlistDetail },
    { path: '/login', component: Login },
    { path: '/register', component: Register },
    { path: '/profile', component: Profile },
    { path: '/admin', component: Admin },
  ],
})

export default router
