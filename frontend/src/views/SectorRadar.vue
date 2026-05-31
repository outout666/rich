<template>
  <section v-loading="pageLoading || running" class="page">
    <div class="page-toolbar">
      <h1 class="page-title">今日板块雷达</h1>
      <div class="toolbar-actions">
        <el-date-picker
          v-model="tradeDate"
          type="date"
          value-format="YYYY-MM-DD"
          :clearable="false"
        />
        <el-button type="primary" :loading="running" @click="handleRunAnalysis">
          更新分析
        </el-button>
      </div>
    </div>

    <el-alert
      v-if="loadError"
      class="page-note"
      :title="loadError"
      type="error"
      :closable="false"
      show-icon
    />

    <el-alert
      v-if="!loadError && latest.analysis?.market_note"
      class="page-note"
      :title="latest.analysis.market_note"
      type="info"
      :closable="false"
      show-icon
    />

    <EmptyState
      v-if="!pageLoading && !loadError && !latest.sectors.length"
      description="暂无板块分析，请先更新分析"
    />
    <el-table v-if="latest.sectors.length" :data="latest.sectors" stripe class="data-table">
      <el-table-column prop="name" label="板块" min-width="120" />
      <el-table-column label="评分" width="90">
        <template #default="{ row }">
          <ScoreTag :value="row.score" />
        </template>
      </el-table-column>
      <el-table-column label="涨跌幅" width="100">
        <template #default="{ row }">{{ formatPercent(row.change_pct) }}</template>
      </el-table-column>
      <el-table-column label="上涨比例" width="110">
        <template #default="{ row }">{{ formatPercent(row.rising_ratio) }}</template>
      </el-table-column>
      <el-table-column label="3日强度" width="110">
        <template #default="{ row }">{{ formatPercent(row.momentum_3d) }}</template>
      </el-table-column>
      <el-table-column prop="note" label="备注" min-width="280" class-name="wrap-cell" />
    </el-table>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'

import { getLatestAnalysis, runAnalysis, type LatestAnalysisResponse } from '../api/client'
import EmptyState from '../components/EmptyState.vue'
import ScoreTag from '../components/ScoreTag.vue'

const latest = reactive<LatestAnalysisResponse>({ analysis: null, sectors: [], stocks: [] })
const tradeDate = ref(formatLocalDate(new Date()))
const pageLoading = ref(true)
const running = ref(false)
const loadError = ref('')

function formatLocalDate(date: Date): string {
  const year = date.getFullYear()
  const month = `${date.getMonth() + 1}`.padStart(2, '0')
  const day = `${date.getDate()}`.padStart(2, '0')
  return `${year}-${month}-${day}`
}

function formatPercent(value: number): string {
  return `${value.toFixed(2)}%`
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : '接口请求失败'
}

async function loadLatest(): Promise<void> {
  Object.assign(latest, await getLatestAnalysis())
}

async function handleRunAnalysis(): Promise<void> {
  running.value = true
  loadError.value = ''
  try {
    // 用户触发更新后，先运行后端分析，再刷新当前展示的数据。
    await runAnalysis(tradeDate.value)
    await loadLatest()
    ElMessage.success('分析已更新')
  } catch (error) {
    loadError.value = getErrorMessage(error)
    ElMessage.error(loadError.value)
  } finally {
    running.value = false
  }
}

onMounted(async () => {
  try {
    await loadLatest()
  } catch (error) {
    loadError.value = getErrorMessage(error)
    ElMessage.error(loadError.value)
  } finally {
    pageLoading.value = false
  }
})
</script>
