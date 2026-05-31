import type {
  AnalysisRun,
  SectorPick,
  StockPick,
  TrackingBatch,
  TrackingDaily,
  WeightSuggestion,
} from '../types'

export const API_BASE = 'http://127.0.0.1:8000/api'

export interface LatestAnalysisResponse {
  analysis: AnalysisRun | null
  sectors: SectorPick[]
  stocks: StockPick[]
}

export interface TrackingDetailResponse {
  batch: TrackingBatch
  rows: TrackingDaily[]
  suggestions: WeightSuggestion[]
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  if (!response.ok) {
    throw new Error(`接口请求失败：${response.status}`)
  }
  return response.json() as Promise<T>
}

export function runAnalysis(tradeDate: string): Promise<{ analysis_run_id: number | null }> {
  const params = new URLSearchParams({ trade_date: tradeDate })
  return requestJson(`${API_BASE}/analysis/run?${params.toString()}`, { method: 'POST' })
}

export function getLatestAnalysis(): Promise<LatestAnalysisResponse> {
  return requestJson(`${API_BASE}/analysis/latest`)
}

export function listTracking(): Promise<{ batches: TrackingBatch[] }> {
  return requestJson(`${API_BASE}/tracking`)
}

export function getTrackingDetail(batchId: number): Promise<TrackingDetailResponse> {
  return requestJson(`${API_BASE}/tracking/${batchId}`)
}
