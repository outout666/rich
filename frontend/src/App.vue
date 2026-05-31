<template>
  <el-container class="app-shell">
    <el-aside class="app-sidebar" width="220px">
      <div class="app-brand">A股短线助手</div>
      <el-menu :default-active="activeView" class="app-menu" @select="activeView = $event">
        <el-menu-item index="sector-radar">今日板块雷达</el-menu-item>
        <el-menu-item index="watchlist">5 支观察股</el-menu-item>
        <el-menu-item index="tracking">5 日跟踪</el-menu-item>
        <el-menu-item index="review-history">复盘记录</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="app-header">
        <span>{{ activeTitle }}</span>
      </el-header>
      <el-main class="app-main">
        <component :is="currentView" />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'

import SectorRadar from './views/SectorRadar.vue'
import Watchlist from './views/Watchlist.vue'
import Tracking from './views/Tracking.vue'
import ReviewHistory from './views/ReviewHistory.vue'

const activeView = ref('sector-radar')

const viewMap = {
  'sector-radar': { title: '今日板块雷达', component: SectorRadar },
  watchlist: { title: '5 支观察股', component: Watchlist },
  tracking: { title: '5 日跟踪', component: Tracking },
  'review-history': { title: '复盘记录', component: ReviewHistory },
} as const

const activeTitle = computed(() => viewMap[activeView.value as keyof typeof viewMap].title)
const currentView = computed(() => viewMap[activeView.value as keyof typeof viewMap].component)
</script>
