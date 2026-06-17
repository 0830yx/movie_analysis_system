<script setup>
import NavBar from './components/NavBar.vue'
import AiFloatWidget from './components/AiFloatWidget.vue'
</script>

<template>
  <div class="app-shell">
    <div class="ambient-bg" aria-hidden="true" />
    <NavBar />
    <main>
      <router-view v-slot="{ Component, route }">
        <component :is="Component" :key="route.fullPath" />
      </router-view>
    </main>
    <AiFloatWidget />
  </div>
</template>

<style>
@import './styles/tokens.css';
@import './styles/effects.css';
@import './styles/animations.css';

.app-shell {
  position: relative;
  min-height: 100vh;
}
</style>
