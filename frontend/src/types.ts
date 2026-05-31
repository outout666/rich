export interface AnalysisRun {
  id: number
  trade_date: string
  generated_at: string
  market_note: string
}

export interface SectorPick {
  id: number
  analysis_run_id: number
  name: string
  score: number
  change_pct: number
  turnover: number
  rising_ratio: number
  momentum_3d: number
  note: string
}

export interface StockPick {
  id: number
  analysis_run_id: number
  symbol: string
  name: string
  sector_name: string
  score: number
  close: number
  change_pct: number
  turnover: number
  volume_ratio: number
  reasons: string
  risks: string
  invalidation: string
}

export interface TrackingBatch {
  id: number
  analysis_run_id: number
  start_date: string
  status: string
  completed_on: string | null
  summary: string
}

export interface TrackingDaily {
  id: number
  batch_id: number
  symbol: string
  trade_date: string
  close: number
  cumulative_return: number
  max_gain: number
  max_drawdown: number
  beat_sector: boolean
  beat_market: boolean
  invalidated: boolean
  basis_still_valid: boolean
  note: string
}

export interface WeightSuggestion {
  id: number
  batch_id: number
  factor: string
  direction: string
  confidence: string
  reason: string
  status: string
}
