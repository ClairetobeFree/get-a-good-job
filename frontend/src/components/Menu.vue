<script setup>
import { useRoute } from 'vue-router'
import navIcon from '../assets/figma/nav-profile.svg'
import activeNavIcon from '../assets/figma/nav-jobs-active.svg'
import sidebarLogo from '../assets/figma/sidebar-logo.svg'

const route = useRoute()
const menus = [
  { path: '/jobs', label: '职位搜索' },
  { path: '/life', label: '地图周边' },
  { path: '/profile', label: '我的档案' },
  { path: '/settings', label: '设置' },
]
</script>

<template>
  <aside class="side-menu">
    <img class="sidebar-logo" :src="sidebarLogo" alt="求职助手" />
    <el-menu :default-active="route.path" :ellipsis="false" router class="side-nav">
      <el-menu-item v-for="item in menus" :key="item.path" :index="item.path">
        <img class="nav-icon" :src="item.path === '/jobs' ? activeNavIcon : navIcon" alt="" />
        <span>{{ item.label }}</span>
      </el-menu-item>
    </el-menu>
  </aside>
</template>

<style scoped>
.side-menu { position: relative; z-index: 2; display: flex; width: var(--layout-sidebar-width); height: calc(100vh - 2 * var(--layout-shell-padding)); flex: 0 0 var(--layout-sidebar-width); flex-direction: column; align-items: center; gap: 30px; padding: 27px 0; overflow: hidden; border-radius: var(--radius-sidebar); background: var(--color-sidebar-surface); box-shadow: var(--shadow-sidebar); }
.sidebar-logo { width: 53px; height: 53px; flex: 0 0 53px; object-fit: contain; }
.side-nav { position: relative; display: flex; width: 100%; height: 360px; flex: 0 0 360px; flex-direction: column; justify-content: space-between; border: 0; background: transparent; }
.side-nav :deep(.el-menu-item) { width: calc(100% - 16px); height: 72px; min-height: 72px; align-self: center; flex-direction: column; justify-content: center; gap: 8px; padding: 8px 4px !important; border-radius: var(--radius-sidebar); color: var(--color-surface-white); font-family: var(--font-family-default); font-size: var(--font-size-body-large); font-weight: var(--font-weight-medium); line-height: 1.2; }
.side-nav :deep(.el-menu-item:hover) { background: var(--color-sidebar-hover); }
.side-nav :deep(.el-menu-item.is-active) { color: var(--color-surface-white); background: var(--color-sidebar-active); }
.nav-icon { width: 25px; height: 25px; flex: 0 0 25px; object-fit: contain; }
@media (max-width: 760px) {
  .side-menu { width: 74px; flex-basis: 74px; }
  .sidebar-logo { width: 46px; height: 46px; }
  .side-nav { height: 62%; flex: 1 1 auto; }
  .side-nav :deep(.el-menu-item) { width: calc(100% - 8px); }
}
</style>
