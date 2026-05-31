<template>
  <section v-loading="listLoading" class="page">
    <h1 class="page-title">5 日跟踪</h1>

    <el-alert
      v-if="listError"
      class="page-note"
      :title="listError"
      type="error"
      :closable="false"
      show-icon
    />

    <EmptyState
      v-if="!listLoading && !listError && !batches.length"
      description="暂无跟踪批次，生成观察股后会自动创建"
    />
    <el-table
      v-if="batches.length"
      :data="batches"
      stripe
      highlight-current-row
      class="data-table clickable-table"
      @row-click="selectBatch"
    >
      <el-table-column prop="id" label="批次" width="80" />
      <el-table-column prop="start_date" label="开始日期" width="120" />
      <el-table-column prop="status" label="状态" width="110" />
      <el-table-column prop="completed_on" label="完成日期" width="120">
        <template #default="{ row }">{{ row.completed_on || '-' }}</template>
      </el-table-column>
      <el-table-column prop="summary" label="复盘备注" min-width="320" class-name="wrap-cell" />
    </el-table>

    <section v-if="selectedBatch" v-loading="detailLoading" class="detail-section">
      <h2 class="section-title">批次 {{ selectedBatch.id }} 跟踪明细</h2>

      <el-alert
        v-if="detailError"
        class="page-note"
        :title="detailError"
        type="error"
        :closable="false"
        show-icon
      />

      <EmptyState v-if="!detailLoading && !detailError && !rows.length" description="暂无跟踪明细" />
      <el-table v-if="rows.length" :data="rows" stripe class="data-table">
        <el-table-column prop="symbol" label="代码" width="100" />
        <el-table-column prop="trade_date" label="日期" width="120" />
        <el-table-column label="收盘价" width="100">
          <template #default="{ row }">{{ formatNumber(row.close) }}</template>
        </el-table-column>
        <el-table-column label="累计收益" width="110">
          <template #default="{ row }">{{ formatPercent(row.cumulative_return) }}</template>
        </el-table-column>
        <el-table-column label="最大涨幅" width="110">
          <template #default="{ row }">{{ formatPercent(row.max_gain) }}</template>
        </el-table-column>
        <el-table-column label="最大回撤" width="110">
          <template #default="{ row }">{{ formatPercent(row.max_drawdown) }}</template>
        </el-table-column>
        <el-table-column label="跑赢板块" width="100">
          <template #default="{ row }">{{ formatBoolean(row.beat_sector) }}</template>
        </el-table-column>
        <el-table-column label="跑赢大盘" width="100">
          <template #default="{ row }">{{ formatBoolean(row.beat_market) }}</template>
        </el-table-column>
        <el-table-column label="触发失效" width="100">
          <template #default="{ row }">{{ formatBoolean(row.invalidated) }}</template>
        </el-table-column>
        <el-table-column label="逻辑有效" width="100">
          <template #default="{ row }">{{ formatBoolean(row.basis_still_valid) }}</template>
        </el-table-column>
        <el-table-column prop="note" label="备注" min-width="260" class-name="wrap-cell" />
      </el-table>

      <h2 class="section-title">权重修正建议</h2>
      <EmptyState
        v-if="!detailLoading && !detailError && !suggestions.length"
        description="暂无权重修正建议"
      />
      <el-table v-if="suggestions.length" :data="suggestions" stripe class="data-table">
        <el-table-column prop="factor" label="因子" width="140" />
        <el-table-column prop="direction" label="方向" width="100" />
        <el-table-column prop="confidence" label="置信度" width="100" />
        <el-table-column prop="reason" label="建议依据" min-width="320" class-name="wrap-cell" />
        <el-table-column prop="status" label="状态" width="100" />
      </el-table>
    </section>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, ref } from 'vue'

import { getTrackingDetail, listTracking } from '../api/client'
import EmptyState from '../components/EmptyState.vue'
import type { TrackingBatch, TrackingDaily, WeightSuggestion } from '../types'

const batches = ref<TrackingBatch[]>([])
const selectedBatch = ref<TrackingBatch | null>(null)
const rows = ref<TrackingDaily[]>([])
const suggestions = ref<WeightSuggestion[]>([])
const listLoading = ref(true)
const listError = ref('')
const detailLoading = ref(false)
const detailError = ref('')
let detailRequestId = 0

function formatNumber(value: number): string {
  return value.toFixed(2)
}

function formatPercent(value: number): string {
  return `${value.toFixed(2)}%`
}

function formatBoolean(value: boolean): string {
  return value ? '是' : '否'
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : '接口请求失败'
}

async function loadBatches(): Promise<void> {
  const result = await listTracking()
  batches.value = result.batches
}

async function selectBatch(batch: TrackingBatch): Promise<void> {
  const requestId = ++detailRequestId
  selectedBatch.value = batch
  rows.value = []
  suggestions.value = []
  detailError.value = ''
  detailLoading.value = true
  try {
    // 批次切换可能连续触发，用请求编号避免旧响应覆盖新选择。
    const detail = await getTrackingDetail(batch.id)
    if (requestId !== detailRequestId || selectedBatch.value?.id !== batch.id) return
    rows.value = detail.rows
    suggestions.value = detail.suggestions
  } catch (error) {
    if (requestId !== detailRequestId || selectedBatch.value?.id !== batch.id) return
    rows.value = []
    suggestions.value = []
    detailError.value = getErrorMessage(error)
    ElMessage.error(detailError.value)
  } finally {
    if (requestId === detailRequestId && selectedBatch.value?.id === batch.id) {
      detailLoading.value = false
    }
  }
}

onMounted(async () => {
  try {
    await loadBatches()
  } catch (error) {
    listError.value = getErrorMessage(error)
    ElMessage.error(listError.value)
  } finally {
    listLoading.value = false
  }
})
</script>
