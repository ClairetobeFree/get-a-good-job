<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import Menu from './components/Menu.vue'
import AppHeader from './components/AppHeader.vue'

const route = useRoute()
const bare = computed(() => route.meta.bare)
</script>

<template>
  <router-view v-if="bare" />
  <div v-else class="app-shell">
    <Menu />
    <div class="work-area">
      <AppHeader />
      <main class="page-main"><router-view /></main>
    </div>
  </div>
</template>

<style>
* { box-sizing: border-box; }
body { margin: 0; background: var(--color-page-canvas); color: var(--color-text-primary); font-family: var(--font-family-default); }
.app-shell { position: relative; isolation: isolate; display: flex; width: 100%; height: 100vh; min-height: 640px; gap: var(--layout-shell-gap); padding: var(--layout-shell-padding); overflow: hidden; background: var(--color-page-canvas); }
.app-shell::before { position: absolute; z-index: -1; inset: -34vh auto auto -24.3vw; width: 134.8vw; height: 149.1vh; background: var(--background-framework-image) center / 100% 100% no-repeat; content: ''; pointer-events: none; }
.work-area { position: relative; z-index: 1; display: flex; min-width: 0; height: calc(100vh - 2 * var(--layout-shell-padding)); min-height: 0; flex: 1 1 0; flex-direction: column; gap: var(--layout-content-gap); }
.page-main { position: relative; min-width: 0; min-height: 0; flex: 1 1 0; margin: 0; padding: 0; }
@media (max-width: 760px) {
  .app-shell { gap: 12px; padding: 10px; }
  .app-shell { min-height: 560px; }
  .work-area { height: calc(100vh - 20px); }
  .app-shell::before { inset-inline-start: -30vw; width: 170vw; }
}
</style>
