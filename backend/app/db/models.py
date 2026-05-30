from datetime import date, datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class AnalysisRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    trade_date: date = Field(index=True)
    generated_at: datetime
    market_note: str


class SectorPick(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    analysis_run_id: int = Field(index=True, foreign_key="analysisrun.id")
    name: str
    score: float
    change_pct: float
    turnover: float
    rising_ratio: float
    momentum_3d: float
    note: str


class StockPick(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    analysis_run_id: int = Field(index=True, foreign_key="analysisrun.id")
    symbol: str = Field(index=True)
    name: str
    sector_name: str
    score: float
    close: float
    change_pct: float
    turnover: float
    volume_ratio: float
    reasons: str
    risks: str
    invalidation: str


class TrackingBatch(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    analysis_run_id: int = Field(index=True, foreign_key="analysisrun.id")
    start_date: date
    status: str = Field(default="active", index=True)
    completed_on: Optional[date] = None
    summary: str = ""


class TrackingDaily(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    batch_id: int = Field(index=True, foreign_key="trackingbatch.id")
    symbol: str = Field(index=True)
    trade_date: date = Field(index=True)
    close: float
    cumulative_return: float
    max_gain: float
    max_drawdown: float
    beat_sector: bool
    beat_market: bool
    invalidated: bool
    basis_still_valid: bool
    note: str


class WeightSuggestion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    batch_id: int = Field(index=True, foreign_key="trackingbatch.id")
    factor: str
    direction: str
    confidence: str
    reason: str
    status: str = Field(default="pending")
