<template>
  <section v-loading="pageLoading" class="page">
    <h1 class="page-title">复盘记录</h1>

    <el-alert
      v-if="loadError"
      class="page-note"
      :title="loadError"
      type="error"
      :closable="false"
      show-icon
    />

    <EmptyState v-if="!pageLoading && !loadError && !latest.analysis" description="暂无复盘记录" />
    <el-descriptions v-if="latest.analysis" :column="1" border class="summary-descriptions">
      <el-descriptions-item label="分析日期">
        {{ latest.analysis.trade_date }}
      </el-descriptions-item>
      <el-descriptions-item label="生成时间">
        {{ formatDateTime(latest.analysis.generated_at) }}
      </el-descriptions-item>
      <el-descriptions-item label="市场备注">
        <span class="text-wrap">{{ latest.analysis.market_note }}</span>
      </el-descriptions-item>
      <el-descriptions-item label="板块数量">
        {{ latest.sectors.length }}
      </el-descriptions-item>
      <el-descriptions-item label="观察股数量">
        {{ latest.stocks.length }}
      </el-descriptions-item>
    </el-descriptions>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'

import { getLatestAnalysis, type LatestAnalysisResponse } from '../api/client'
import EmptyState from '../components/EmptyState.vue'

const latest = reactive<LatestAnalysisResponse>({ analysis: null, sectors: [], stocks: [] })
const pageLoading = ref(true)
const loadError = ref('')

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : '接口请求失败'
}

function formatDateTime(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('zh-CN')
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
