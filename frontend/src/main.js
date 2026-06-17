import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { vReveal, vRevealStagger, vStagger } from './directives/motion.js'

const app = createApp(App)
app.directive('reveal', vReveal)
app.directive('stagger', vStagger)
app.directive('reveal-stagger', vRevealStagger)
app.use(router).mount('#app')
