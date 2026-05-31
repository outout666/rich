<template>
  <section v-loading="pageLoading" class="page">
    <h1 class="page-title">5 支观察股</h1>

    <el-alert
      v-if="loadError"
      class="page-note"
      :title="loadError"
      type="error"
      :closable="false"
      show-icon
    />

    <EmptyState
      v-if="!pageLoading && !loadError && !latest.stocks.length"
      description="暂无观察股，请先在今日板块雷达中更新分析"
    />
    <el-table v-if="latest.stocks.length" :data="latest.stocks" stripe class="data-table">
      <el-table-column prop="symbol" label="代码" width="100" />
      <el-table-column prop="name" label="名称" width="120" />
      <el-table-column prop="sector_name" label="板块" width="130" />
      <el-table-column label="评分" width="90">
        <template #default="{ row }">
          <ScoreTag :value="row.score" />
        </template>
      </el-table-column>
      <el-table-column label="收盘价" width="100">
        <template #default="{ row }">{{ formatNumber(row.close) }}</template>
      </el-table-column>
      <el-table-column label="涨跌幅" width="100">
        <template #default="{ row }">{{ formatPercent(row.change_pct) }}</template>
      </el-table-column>
      <el-table-column prop="reasons" label="入选原因" min-width="260" class-name="wrap-cell" />
      <el-table-column prop="risks" label="风险" min-width="240" class-name="wrap-cell" />
      <el-table-column prop="invalidation" label="失效条件" min-width="260" class-name="wrap-cell" />
    </el-table>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'

import { getLatestAnalysis, type LatestAnalysisResponse } from '../api/client'
import EmptyState from '../components/EmptyState.vue'
import ScoreTag from '../components/ScoreTag.vue'

const latest = reactive<LatestAnalysisResponse>({ analysis: null, sectors: [], stocks: [] })
const pageLoading = ref(true)
const loadError = ref('')

function formatNumber(value: number): string {
  return value.toFixed(2)
}

function formatPercent(value: number): string {
  return `${value.toFixed(2)}%`
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : '接口请求失败'
}

onMounted(async () => {
  try {
    Object.assign(latest, await getLatestAnalysis())
  } catch (error) {
    loadError.value = getErrorMessage(error)
    ElMessage.error(loadError.value)
  } finally {
    pageLoading.value = false
  }
})
</script>
