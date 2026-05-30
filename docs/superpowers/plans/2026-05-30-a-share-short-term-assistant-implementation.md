# A股短线助手 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a personal local Web App that generates A股盘后强势板块、5 支观察股、5 个交易日跟踪批次和半自动权重修正建议。

**Architecture:** Use a front-end/back-end split. The backend owns data fetching, sample-data fallback, scoring, tracking, persistence, and APIs; the frontend owns dashboards, tables, charts, review flows, and Chinese UI text. Keep AkShare access behind a data-source interface so tests can run with fixed fixtures.

**Tech Stack:** Python, FastAPI, pandas, AkShare, SQLite, SQLModel, APScheduler, pytest, Vue 3, TypeScript, Vite, Element Plus, ECharts.

---

## File Structure

Create these files and directories under `C:\Users\13646\Desktop\rich`:

- `backend/pyproject.toml`: backend package metadata and Python dependencies.
- `backend/app/__init__.py`: backend package marker.
- `backend/app/main.py`: FastAPI app, CORS, router registration.
- `backend/app/core/config.py`: app settings, database path, timezone.
- `backend/app/db/session.py`: SQLModel engine and session helpers.
- `backend/app/db/models.py`: persisted tables for sectors, recommendations, tracking batches, daily tracking, and weight suggestions.
- `backend/app/data_sources/base.py`: provider protocol and normalized data structures.
- `backend/app/data_sources/fixtures.py`: deterministic fixture provider used by tests and offline runs.
- `backend/app/data_sources/akshare_provider.py`: AkShare provider wrapped behind the same interface.
- `backend/app/services/scoring.py`: sector scoring, stock scoring, and risk filtering.
- `backend/app/services/explanations.py`: Chinese explanation and risk note generation.
- `backend/app/services/analysis.py`: orchestration for creating one daily analysis result.
- `backend/app/services/tracking.py`: 5 trading-day tracking, review summary, and semi-automatic weight suggestions.
- `backend/app/api/routes.py`: API endpoints used by the Vue app.
- `backend/tests/conftest.py`: pytest fixtures with a temporary SQLite database.
- `backend/tests/test_scoring.py`: deterministic scoring tests.
- `backend/tests/test_tracking.py`: tracking and weight suggestion tests.
- `backend/tests/test_api.py`: FastAPI endpoint tests.
- `frontend/package.json`: frontend dependencies and scripts.
- `frontend/tsconfig.json`: TypeScript project settings for Vue.
- `frontend/vite.config.ts`: Vite Vue plugin configuration.
- `frontend/index.html`: Vite entry document with UTF-8 charset.
- `frontend/src/main.ts`: Vue app bootstrap.
- `frontend/src/App.vue`: app layout and navigation.
- `frontend/src/api/client.ts`: typed API client.
- `frontend/src/types.ts`: frontend data types matching backend API responses.
- `frontend/src/views/SectorRadar.vue`: strong-sector page.
- `frontend/src/views/Watchlist.vue`: 5-stock watchlist page.
- `frontend/src/views/Tracking.vue`: 5-day tracking and weight suggestion page.
- `frontend/src/views/ReviewHistory.vue`: saved analysis history page.
- `frontend/src/components/ScoreTag.vue`: reusable score display.
- `frontend/src/components/EmptyState.vue`: Chinese empty/error state.
- `frontend/src/styles.css`: global styles.
- `README.md`: local setup, run, and test commands.

The current folder is not a Git repository. Do not run `git init` or write commit steps unless the user explicitly asks for version control.

---

### Task 1: Backend Project Skeleton

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/db/session.py`
- Create: `backend/app/db/models.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Create backend dependency file**

Write `backend/pyproject.toml`:

```toml
[project]
name = "a-share-short-term-assistant"
version = "0.1.0"
description = "Personal A-share short-term sector and stock tracking assistant"
requires-python = ">=3.11"
dependencies = [
  "akshare>=1.16.0",
  "apscheduler>=3.10.4",
  "fastapi>=0.115.0",
  "httpx>=0.27.0",
  "pandas>=2.2.0",
  "pydantic>=2.8.0",
  "sqlmodel>=0.0.22",
  "uvicorn[standard]>=0.30.0"
]

[project.optional-dependencies]
test = [
  "pytest>=8.2.0"
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

- [ ] **Step 2: Create backend package marker**

Write `backend/app/__init__.py`:

```python
"""A股短线助手后端包。"""
```

- [ ] **Step 3: Create settings module**

Write `backend/app/core/config.py`:

```python
from pathlib import Path
from zoneinfo import ZoneInfo

APP_TIMEZONE = ZoneInfo("Asia/Shanghai")
BACKEND_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_ROOT / "data"
DATABASE_PATH = DATA_DIR / "assistant.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"
```

- [ ] **Step 4: Create database session helper**

Write `backend/app/db/session.py`:

```python
from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import DATA_DIR, DATABASE_URL

engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
```

- [ ] **Step 5: Create database models**

Write `backend/app/db/models.py`:

```python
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
    analysis_run_id: int = Field(index=True)
    name: str
    score: float
    change_pct: float
    turnover: float
    rising_ratio: float
    momentum_3d: float
    note: str


class StockPick(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    analysis_run_id: int = Field(index=True)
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
    analysis_run_id: int = Field(index=True)
    start_date: date
    status: str = Field(default="active", index=True)
    completed_on: Optional[date] = None
    summary: str = ""


class TrackingDaily(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    batch_id: int = Field(index=True)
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
    batch_id: int = Field(index=True)
    factor: str
    direction: str
    confidence: str
    reason: str
    status: str = Field(default="pending")
```

- [ ] **Step 6: Create FastAPI app**

Write `backend/app/main.py`:

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="A股短线助手", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 7: Create pytest fixtures**

Write `backend/tests/conftest.py`:

```python
from collections.abc import Generator

import pytest
from sqlmodel import Session, SQLModel, create_engine


@pytest.fixture()
def memory_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
```

- [ ] **Step 8: Verify backend skeleton**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[test]"
.\.venv\Scripts\python -c "from app.main import app; print(app.title)"
```

Expected: `A股短线助手`.

---

### Task 2: Data Source Fixtures and Provider Interface

**Files:**
- Create: `backend/app/data_sources/base.py`
- Create: `backend/app/data_sources/fixtures.py`
- Create: `backend/app/data_sources/akshare_provider.py`
- Create: `backend/tests/test_data_sources.py`

- [ ] **Step 1: Define normalized data structures**

Write `backend/app/data_sources/base.py`:

```python
from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass(frozen=True)
class SectorSnapshot:
    trade_date: date
    name: str
    change_pct: float
    turnover: float
    rising_ratio: float
    momentum_3d: float


@dataclass(frozen=True)
class StockSnapshot:
    trade_date: date
    symbol: str
    name: str
    sector_name: str
    close: float
    change_pct: float
    turnover: float
    turnover_rate: float
    volume_ratio: float
    relative_strength_3d: float
    above_ma5: bool
    breakout: bool
    is_st: bool
    has_delisting_risk: bool
    one_line_limit_up_days: int


@dataclass(frozen=True)
class MarketSnapshot:
    trade_date: date
    index_change_pct: float


class MarketDataProvider(Protocol):
    def get_market_snapshot(self, trade_date: date) -> MarketSnapshot:
        ...

    def get_sector_snapshots(self, trade_date: date) -> list[SectorSnapshot]:
        ...

    def get_stock_snapshots(self, trade_date: date) -> list[StockSnapshot]:
        ...
```

- [ ] **Step 2: Create deterministic fixture provider**

Write `backend/app/data_sources/fixtures.py`:

```python
from datetime import date

from app.data_sources.base import MarketSnapshot, SectorSnapshot, StockSnapshot


class FixtureMarketDataProvider:
    def get_market_snapshot(self, trade_date: date) -> MarketSnapshot:
        return MarketSnapshot(trade_date=trade_date, index_change_pct=0.8)

    def get_sector_snapshots(self, trade_date: date) -> list[SectorSnapshot]:
        return [
            SectorSnapshot(trade_date, "机器人", 4.2, 980_000_000, 0.82, 6.4),
            SectorSnapshot(trade_date, "半导体", 2.9, 820_000_000, 0.71, 4.8),
            SectorSnapshot(trade_date, "证券", 1.4, 620_000_000, 0.58, 2.1),
            SectorSnapshot(trade_date, "白酒", -0.7, 410_000_000, 0.32, -1.8),
        ]

    def get_stock_snapshots(self, trade_date: date) -> list[StockSnapshot]:
        return [
            StockSnapshot(trade_date, "300001", "机器人样例A", "机器人", 18.2, 8.1, 220_000_000, 9.8, 2.6, 5.4, True, True, False, False, 0),
            StockSnapshot(trade_date, "300002", "机器人样例B", "机器人", 12.6, 5.7, 180_000_000, 7.4, 2.1, 4.3, True, False, False, False, 0),
            StockSnapshot(trade_date, "600001", "机器人样例C", "机器人", 9.4, 3.8, 90_000_000, 4.2, 1.6, 2.7, True, False, False, False, 0),
            StockSnapshot(trade_date, "688001", "半导体样例A", "半导体", 42.5, 6.2, 260_000_000, 6.8, 2.4, 4.9, True, True, False, False, 0),
            StockSnapshot(trade_date, "688002", "半导体样例B", "半导体", 31.8, 4.9, 210_000_000, 5.9, 1.9, 3.1, True, False, False, False, 0),
            StockSnapshot(trade_date, "600999", "证券样例A", "证券", 15.1, 2.1, 160_000_000, 3.5, 1.2, 1.3, False, False, False, False, 0),
            StockSnapshot(trade_date, "000001", "低流动样例", "机器人", 6.3, 4.1, 12_000_000, 1.1, 0.9, 2.0, True, False, False, False, 0),
            StockSnapshot(trade_date, "000002", "ST风险样例", "机器人", 3.2, 5.0, 70_000_000, 4.5, 1.8, 2.9, True, False, True, False, 0),
        ]
```

- [ ] **Step 3: Create AkShare provider wrapper**

Write `backend/app/data_sources/akshare_provider.py`:

```python
from datetime import date

from app.data_sources.base import MarketSnapshot, SectorSnapshot, StockSnapshot


class AkShareMarketDataProvider:
    def get_market_snapshot(self, trade_date: date) -> MarketSnapshot:
        import akshare as ak

        df = ak.stock_zh_index_daily(symbol="sh000001")
        row = df.tail(1).iloc[0]
        open_price = float(row["open"])
        close_price = float(row["close"])
        change_pct = (close_price - open_price) / open_price * 100
        return MarketSnapshot(trade_date=trade_date, index_change_pct=round(change_pct, 2))

    def get_sector_snapshots(self, trade_date: date) -> list[SectorSnapshot]:
        import akshare as ak

        df = ak.stock_board_industry_name_em()
        sectors: list[SectorSnapshot] = []
        for _, row in df.iterrows():
            sectors.append(
                SectorSnapshot(
                    trade_date=trade_date,
                    name=str(row["板块名称"]),
                    change_pct=float(row["涨跌幅"]),
                    turnover=float(row.get("总市值", 0) or 0),
                    rising_ratio=0.0,
                    momentum_3d=0.0,
                )
            )
        return sectors

    def get_stock_snapshots(self, trade_date: date) -> list[StockSnapshot]:
        import akshare as ak

        df = ak.stock_zh_a_spot_em()
        stocks: list[StockSnapshot] = []
        for _, row in df.iterrows():
            name = str(row["名称"])
            symbol = str(row["代码"]).zfill(6)
            stocks.append(
                StockSnapshot(
                    trade_date=trade_date,
                    symbol=symbol,
                    name=name,
                    sector_name="未分类",
                    close=float(row.get("最新价", 0) or 0),
                    change_pct=float(row.get("涨跌幅", 0) or 0),
                    turnover=float(row.get("成交额", 0) or 0),
                    turnover_rate=float(row.get("换手率", 0) or 0),
                    volume_ratio=float(row.get("量比", 0) or 0),
                    relative_strength_3d=0.0,
                    above_ma5=False,
                    breakout=False,
                    is_st=("ST" in name.upper()),
                    has_delisting_risk=("退" in name),
                    one_line_limit_up_days=0,
                )
            )
        return stocks
```

- [ ] **Step 4: Test fixture provider**

Write `backend/tests/test_data_sources.py`:

```python
from datetime import date

from app.data_sources.fixtures import FixtureMarketDataProvider


def test_fixture_provider_returns_chinese_sector_names() -> None:
    provider = FixtureMarketDataProvider()
    sectors = provider.get_sector_snapshots(date(2026, 5, 29))

    assert sectors[0].name == "机器人"
    assert sectors[0].change_pct > 0


def test_fixture_provider_contains_risk_samples() -> None:
    provider = FixtureMarketDataProvider()
    stocks = provider.get_stock_snapshots(date(2026, 5, 29))

    assert any(stock.is_st for stock in stocks)
    assert any(stock.turnover < 20_000_000 for stock in stocks)
```

- [ ] **Step 5: Verify data source tests**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m pytest tests\test_data_sources.py -q
```

Expected: `2 passed`.

---

### Task 3: Scoring and Chinese Explanations

**Files:**
- Create: `backend/app/services/scoring.py`
- Create: `backend/app/services/explanations.py`
- Create: `backend/tests/test_scoring.py`

- [ ] **Step 1: Write scoring service**

Write `backend/app/services/scoring.py`:

```python
from dataclasses import dataclass

from app.data_sources.base import SectorSnapshot, StockSnapshot


@dataclass(frozen=True)
class SectorScore:
    snapshot: SectorSnapshot
    score: float


@dataclass(frozen=True)
class StockScore:
    snapshot: StockSnapshot
    score: float
    reasons: list[str]
    risks: list[str]


def score_sector(snapshot: SectorSnapshot) -> SectorScore:
    score = 0.0
    score += snapshot.change_pct * 8
    score += min(snapshot.turnover / 100_000_000, 12)
    score += snapshot.rising_ratio * 20
    score += snapshot.momentum_3d * 4
    if snapshot.change_pct > 6:
        score -= 8
    if snapshot.rising_ratio < 0.45:
        score -= 10
    return SectorScore(snapshot=snapshot, score=round(score, 2))


def rank_sectors(sectors: list[SectorSnapshot], limit: int = 3) -> list[SectorScore]:
    scored = [score_sector(sector) for sector in sectors]
    return sorted(scored, key=lambda item: item.score, reverse=True)[:limit]


def score_stock(stock: StockSnapshot, strong_sector_names: set[str]) -> StockScore | None:
    if stock.sector_name not in strong_sector_names:
        return None
    risks: list[str] = []
    reasons: list[str] = []
    if stock.is_st or stock.has_delisting_risk:
        return None
    if stock.turnover < 50_000_000:
        return None
    if stock.one_line_limit_up_days >= 2:
        return None

    score = 0.0
    score += stock.change_pct * 5
    score += min(stock.turnover / 50_000_000, 10)
    score += stock.turnover_rate * 1.5
    score += stock.volume_ratio * 6
    score += stock.relative_strength_3d * 4

    if stock.above_ma5:
        score += 8
        reasons.append("价格站上 5 日均线，短线趋势保持较强。")
    else:
        risks.append("价格未站上 5 日均线，趋势确认度不足。")

    if stock.breakout:
        score += 10
        reasons.append("出现放量突破特征，资金关注度提升。")

    if stock.change_pct > 9:
        score -= 8
        risks.append("当日涨幅过高，追高回撤风险增加。")

    if stock.volume_ratio >= 1.5:
        reasons.append("量比较高，成交活跃度优于常态。")

    if stock.relative_strength_3d > 2:
        reasons.append("近 3 日相对强度较好，表现强于同类标的。")

    return StockScore(snapshot=stock, score=round(score, 2), reasons=reasons, risks=risks)


def rank_stocks(stocks: list[StockSnapshot], strong_sector_names: set[str], limit: int = 5) -> list[StockScore]:
    scored = [score_stock(stock, strong_sector_names) for stock in stocks]
    valid = [item for item in scored if item is not None]
    return sorted(valid, key=lambda item: item.score, reverse=True)[:limit]
```

- [ ] **Step 2: Write explanation service**

Write `backend/app/services/explanations.py`:

```python
from app.services.scoring import SectorScore, StockScore


def sector_note(score: SectorScore) -> str:
    sector = score.snapshot
    notes: list[str] = []
    if sector.change_pct > 3:
        notes.append("板块涨幅靠前，短线资金关注度较高。")
    if sector.rising_ratio > 0.7:
        notes.append("板块内上涨家数占比较高，说明资金共振较好。")
    if sector.momentum_3d > 3:
        notes.append("近 3 日延续强于大盘，热度有连续性。")
    if sector.change_pct > 6:
        notes.append("短期涨幅偏高，追高风险增加。")
    return "".join(notes) or "板块表现一般，仅作为低优先级观察。"


def stock_reasons_text(score: StockScore) -> str:
    return "".join(score.reasons) or "综合评分进入观察名单，但缺少单一突出的入选依据。"


def stock_risks_text(score: StockScore) -> str:
    return "".join(score.risks) or "暂未触发主要风险过滤条件，仍需结合盘面复核。"


def stock_invalidation_text(score: StockScore) -> str:
    return "跌破 5 日均线且成交额明显萎缩，或所属板块跌出强势榜前 5，短线观察逻辑失效。"
```

- [ ] **Step 3: Test scoring behavior**

Write `backend/tests/test_scoring.py`:

```python
from datetime import date

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.services.explanations import sector_note, stock_invalidation_text, stock_reasons_text
from app.services.scoring import rank_sectors, rank_stocks


def test_sector_ranking_prefers_strong_robotics_sector() -> None:
    provider = FixtureMarketDataProvider()
    sectors = provider.get_sector_snapshots(date(2026, 5, 29))

    ranked = rank_sectors(sectors)

    assert ranked[0].snapshot.name == "机器人"
    assert "板块涨幅靠前" in sector_note(ranked[0])


def test_stock_ranking_filters_st_and_low_liquidity() -> None:
    provider = FixtureMarketDataProvider()
    trade_date = date(2026, 5, 29)
    sectors = rank_sectors(provider.get_sector_snapshots(trade_date))
    stocks = provider.get_stock_snapshots(trade_date)

    ranked = rank_stocks(stocks, {sector.snapshot.name for sector in sectors})
    symbols = {item.snapshot.symbol for item in ranked}

    assert "000001" not in symbols
    assert "000002" not in symbols
    assert len(ranked) == 5


def test_stock_explanation_contains_chinese_reason_and_invalidation() -> None:
    provider = FixtureMarketDataProvider()
    trade_date = date(2026, 5, 29)
    sectors = rank_sectors(provider.get_sector_snapshots(trade_date))
    ranked = rank_stocks(provider.get_stock_snapshots(trade_date), {sector.snapshot.name for sector in sectors})

    assert "短线" in stock_invalidation_text(ranked[0])
    assert "。" in stock_reasons_text(ranked[0])
```

- [ ] **Step 4: Verify scoring tests**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m pytest tests\test_scoring.py -q
```

Expected: `3 passed`.

---

### Task 4: Daily Analysis Persistence

**Files:**
- Create: `backend/app/services/analysis.py`
- Modify: `backend/app/db/models.py`
- Create: `backend/tests/test_analysis.py`

- [ ] **Step 1: Write analysis orchestration service**

Write `backend/app/services/analysis.py`:

```python
from datetime import date, datetime

from sqlmodel import Session

from app.core.config import APP_TIMEZONE
from app.data_sources.base import MarketDataProvider
from app.db.models import AnalysisRun, SectorPick, StockPick, TrackingBatch
from app.services.explanations import sector_note, stock_invalidation_text, stock_reasons_text, stock_risks_text
from app.services.scoring import rank_sectors, rank_stocks


def create_daily_analysis(session: Session, provider: MarketDataProvider, trade_date: date) -> AnalysisRun:
    market = provider.get_market_snapshot(trade_date)
    sectors = rank_sectors(provider.get_sector_snapshots(trade_date))
    if not sectors:
        raise ValueError("没有可用于分析的板块数据。")

    stocks = rank_stocks(provider.get_stock_snapshots(trade_date), {sector.snapshot.name for sector in sectors})
    if not stocks:
        raise ValueError("今日无满足条件的观察股。")

    run = AnalysisRun(
        trade_date=trade_date,
        generated_at=datetime.now(APP_TIMEZONE),
        market_note=f"上证指数参考涨跌幅 {market.index_change_pct:.2f}%。",
    )
    session.add(run)
    session.commit()
    session.refresh(run)

    for sector_score in sectors:
        sector = sector_score.snapshot
        session.add(
            SectorPick(
                analysis_run_id=run.id,
                name=sector.name,
                score=sector_score.score,
                change_pct=sector.change_pct,
                turnover=sector.turnover,
                rising_ratio=sector.rising_ratio,
                momentum_3d=sector.momentum_3d,
                note=sector_note(sector_score),
            )
        )

    for stock_score in stocks:
        stock = stock_score.snapshot
        session.add(
            StockPick(
                analysis_run_id=run.id,
                symbol=stock.symbol,
                name=stock.name,
                sector_name=stock.sector_name,
                score=stock_score.score,
                close=stock.close,
                change_pct=stock.change_pct,
                turnover=stock.turnover,
                volume_ratio=stock.volume_ratio,
                reasons=stock_reasons_text(stock_score),
                risks=stock_risks_text(stock_score),
                invalidation=stock_invalidation_text(stock_score),
            )
        )

    session.add(TrackingBatch(analysis_run_id=run.id, start_date=trade_date))
    session.commit()
    session.refresh(run)
    return run
```

- [ ] **Step 2: Test daily analysis persistence**

Write `backend/tests/test_analysis.py`:

```python
from datetime import date

from sqlmodel import select

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.db.models import AnalysisRun, SectorPick, StockPick, TrackingBatch
from app.services.analysis import create_daily_analysis


def test_create_daily_analysis_persists_picks_and_tracking_batch(memory_session) -> None:
    run = create_daily_analysis(memory_session, FixtureMarketDataProvider(), date(2026, 5, 29))

    sectors = memory_session.exec(select(SectorPick).where(SectorPick.analysis_run_id == run.id)).all()
    stocks = memory_session.exec(select(StockPick).where(StockPick.analysis_run_id == run.id)).all()
    batches = memory_session.exec(select(TrackingBatch).where(TrackingBatch.analysis_run_id == run.id)).all()

    assert memory_session.get(AnalysisRun, run.id).market_note.startswith("上证指数")
    assert len(sectors) == 3
    assert len(stocks) == 5
    assert len(batches) == 1
    assert stocks[0].reasons.endswith("。")
```

- [ ] **Step 3: Verify analysis tests**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m pytest tests\test_analysis.py -q
```

Expected: `1 passed`.

---

### Task 5: 5-Day Tracking and Semi-Automatic Weight Suggestions

**Files:**
- Create: `backend/app/services/tracking.py`
- Create: `backend/tests/test_tracking.py`

- [ ] **Step 1: Write tracking service**

Write `backend/app/services/tracking.py`:

```python
from datetime import date

from sqlmodel import Session, select

from app.data_sources.base import MarketDataProvider
from app.db.models import StockPick, TrackingBatch, TrackingDaily, WeightSuggestion


def update_tracking_batch(session: Session, provider: MarketDataProvider, batch_id: int, trade_date: date) -> None:
    batch = session.get(TrackingBatch, batch_id)
    if batch is None:
        raise ValueError("跟踪批次不存在。")
    picks = session.exec(select(StockPick).where(StockPick.analysis_run_id == batch.analysis_run_id)).all()
    current_stocks = {stock.symbol: stock for stock in provider.get_stock_snapshots(trade_date)}
    market = provider.get_market_snapshot(trade_date)

    for pick in picks:
        current = current_stocks.get(pick.symbol)
        if current is None:
            continue
        cumulative_return = (current.close - pick.close) / pick.close * 100
        max_gain = max(cumulative_return, current.change_pct)
        max_drawdown = min(0.0, cumulative_return)
        invalidated = (not current.above_ma5) or current.change_pct < -4
        basis_still_valid = current.sector_name == pick.sector_name and current.volume_ratio >= 1.0 and not invalidated
        note = "原始依据仍然成立。" if basis_still_valid else "原始依据减弱或失效，需要降低观察优先级。"
        session.add(
            TrackingDaily(
                batch_id=batch.id,
                symbol=pick.symbol,
                trade_date=trade_date,
                close=current.close,
                cumulative_return=round(cumulative_return, 2),
                max_gain=round(max_gain, 2),
                max_drawdown=round(max_drawdown, 2),
                beat_sector=current.relative_strength_3d > 0,
                beat_market=cumulative_return > market.index_change_pct,
                invalidated=invalidated,
                basis_still_valid=basis_still_valid,
                note=note,
            )
        )
    session.commit()


def complete_batch_if_ready(session: Session, batch_id: int, minimum_records: int = 25) -> list[WeightSuggestion]:
    batch = session.get(TrackingBatch, batch_id)
    if batch is None:
        raise ValueError("跟踪批次不存在。")
    records = session.exec(select(TrackingDaily).where(TrackingDaily.batch_id == batch_id)).all()
    if len(records) < minimum_records:
        batch.summary = "样本数量不足，暂不建议调整权重，仅记录观察结果。"
        session.add(batch)
        session.commit()
        return []

    invalidated_count = sum(1 for item in records if item.invalidated)
    beat_market_count = sum(1 for item in records if item.beat_market)
    suggestions: list[WeightSuggestion] = []

    if beat_market_count >= len(records) * 0.6:
        suggestions.append(
            WeightSuggestion(
                batch_id=batch_id,
                factor="相对强度",
                direction="up",
                confidence="medium",
                reason="多数观察记录跑赢大盘，建议小幅提高相对强度权重。",
            )
        )
    if invalidated_count >= len(records) * 0.4:
        suggestions.append(
            WeightSuggestion(
                batch_id=batch_id,
                factor="追高风险扣分",
                direction="up",
                confidence="medium",
                reason="失效条件触发较频繁，建议提高追高和趋势破坏的风险扣分。",
            )
        )

    batch.status = "completed"
    batch.completed_on = max(item.trade_date for item in records)
    batch.summary = "已完成 5 个交易日跟踪，系统生成半自动权重修正建议。"
    session.add(batch)
    for suggestion in suggestions:
        session.add(suggestion)
    session.commit()
    return suggestions
```

- [ ] **Step 2: Write tracking tests**

Write `backend/tests/test_tracking.py`:

```python
from datetime import date, timedelta

from sqlmodel import select

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.db.models import TrackingBatch, TrackingDaily, WeightSuggestion
from app.services.analysis import create_daily_analysis
from app.services.tracking import complete_batch_if_ready, update_tracking_batch


def test_update_tracking_batch_records_daily_rows(memory_session) -> None:
    provider = FixtureMarketDataProvider()
    run = create_daily_analysis(memory_session, provider, date(2026, 5, 29))
    batch = memory_session.exec(select(TrackingBatch).where(TrackingBatch.analysis_run_id == run.id)).one()

    update_tracking_batch(memory_session, provider, batch.id, date(2026, 6, 1))
    rows = memory_session.exec(select(TrackingDaily).where(TrackingDaily.batch_id == batch.id)).all()

    assert len(rows) == 5
    assert rows[0].note.endswith("。")


def test_complete_batch_requires_enough_samples_before_suggesting(memory_session) -> None:
    provider = FixtureMarketDataProvider()
    run = create_daily_analysis(memory_session, provider, date(2026, 5, 29))
    batch = memory_session.exec(select(TrackingBatch).where(TrackingBatch.analysis_run_id == run.id)).one()

    update_tracking_batch(memory_session, provider, batch.id, date(2026, 6, 1))
    suggestions = complete_batch_if_ready(memory_session, batch.id)
    refreshed = memory_session.get(TrackingBatch, batch.id)

    assert suggestions == []
    assert "样本数量不足" in refreshed.summary


def test_complete_batch_creates_weight_suggestion_after_five_days(memory_session) -> None:
    provider = FixtureMarketDataProvider()
    run = create_daily_analysis(memory_session, provider, date(2026, 5, 29))
    batch = memory_session.exec(select(TrackingBatch).where(TrackingBatch.analysis_run_id == run.id)).one()

    for offset in range(1, 6):
        update_tracking_batch(memory_session, provider, batch.id, date(2026, 5, 29) + timedelta(days=offset))
    suggestions = complete_batch_if_ready(memory_session, batch.id)
    stored = memory_session.exec(select(WeightSuggestion).where(WeightSuggestion.batch_id == batch.id)).all()

    assert len(suggestions) >= 1
    assert len(stored) == len(suggestions)
    assert stored[0].status == "pending"
```

- [ ] **Step 3: Verify tracking tests**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m pytest tests\test_tracking.py -q
```

Expected: `3 passed`.

---

### Task 6: Backend API Routes

**Files:**
- Create: `backend/app/api/routes.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_api.py`

- [ ] **Step 1: Write API routes**

Write `backend/app/api/routes.py`:

```python
from datetime import date

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.db.models import AnalysisRun, SectorPick, StockPick, TrackingBatch, TrackingDaily, WeightSuggestion
from app.db.session import get_session
from app.services.analysis import create_daily_analysis
from app.services.tracking import complete_batch_if_ready, update_tracking_batch

router = APIRouter(prefix="/api")


@router.post("/analysis/run")
def run_analysis(trade_date: date, session: Session = Depends(get_session)) -> dict[str, int]:
    run = create_daily_analysis(session, FixtureMarketDataProvider(), trade_date)
    return {"analysis_run_id": run.id}


@router.get("/analysis/latest")
def latest_analysis(session: Session = Depends(get_session)) -> dict:
    run = session.exec(select(AnalysisRun).order_by(AnalysisRun.generated_at.desc())).first()
    if run is None:
        return {"analysis": None, "sectors": [], "stocks": []}
    sectors = session.exec(select(SectorPick).where(SectorPick.analysis_run_id == run.id).order_by(SectorPick.score.desc())).all()
    stocks = session.exec(select(StockPick).where(StockPick.analysis_run_id == run.id).order_by(StockPick.score.desc())).all()
    return {"analysis": run, "sectors": sectors, "stocks": stocks}


@router.get("/tracking")
def list_tracking(session: Session = Depends(get_session)) -> dict:
    batches = session.exec(select(TrackingBatch).order_by(TrackingBatch.start_date.desc())).all()
    return {"batches": batches}


@router.post("/tracking/{batch_id}/update")
def update_tracking(batch_id: int, trade_date: date, session: Session = Depends(get_session)) -> dict[str, str]:
    update_tracking_batch(session, FixtureMarketDataProvider(), batch_id, trade_date)
    return {"status": "updated"}


@router.post("/tracking/{batch_id}/complete")
def complete_tracking(batch_id: int, session: Session = Depends(get_session)) -> dict:
    suggestions = complete_batch_if_ready(session, batch_id)
    return {"suggestions": suggestions}


@router.get("/tracking/{batch_id}")
def tracking_detail(batch_id: int, session: Session = Depends(get_session)) -> dict:
    batch = session.get(TrackingBatch, batch_id)
    rows = session.exec(select(TrackingDaily).where(TrackingDaily.batch_id == batch_id)).all()
    suggestions = session.exec(select(WeightSuggestion).where(WeightSuggestion.batch_id == batch_id)).all()
    return {"batch": batch, "rows": rows, "suggestions": suggestions}
```

- [ ] **Step 2: Register router**

Modify `backend/app/main.py` to import and include the router:

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="A股短线助手", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 3: Write API tests**

Write `backend/tests/test_api.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_run_and_read_latest_analysis() -> None:
    client = TestClient(app)
    response = client.post("/api/analysis/run", params={"trade_date": "2026-05-29"})
    assert response.status_code == 200

    latest = client.get("/api/analysis/latest")
    payload = latest.json()

    assert payload["analysis"]["market_note"].startswith("上证指数")
    assert len(payload["sectors"]) == 3
    assert len(payload["stocks"]) == 5
```

- [ ] **Step 4: Verify API tests**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m pytest tests\test_api.py -q
```

Expected: `2 passed`.

---

### Task 7: Vue 3 Frontend Skeleton

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/src/main.ts`
- Create: `frontend/src/App.vue`
- Create: `frontend/src/types.ts`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/components/ScoreTag.vue`
- Create: `frontend/src/components/EmptyState.vue`
- Create: `frontend/src/styles.css`

- [ ] **Step 1: Create frontend package file**

Write `frontend/package.json`:

```json
{
  "scripts": {
    "dev": "vite --host 127.0.0.1",
    "build": "vue-tsc -b && vite build",
    "preview": "vite preview --host 127.0.0.1"
  },
  "dependencies": {
    "@vitejs/plugin-vue": "^5.1.0",
    "echarts": "^5.5.1",
    "element-plus": "^2.8.0",
    "vite": "^5.4.0",
    "vue": "^3.5.0"
  },
  "devDependencies": {
    "typescript": "^5.5.0",
    "vue-tsc": "^2.0.29"
  }
}
```

- [ ] **Step 2: Create HTML entry with UTF-8**

Write `frontend/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "module": "ESNext",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "moduleResolution": "Bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "preserve",
    "strict": true
  },
  "include": ["src/**/*.ts", "src/**/*.vue"],
  "references": []
}
```

Write `frontend/vite.config.ts`:

```ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '127.0.0.1',
    port: 5173
  }
})
```

- [ ] **Step 3: Create HTML entry with UTF-8**

Write `frontend/index.html`:

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>A股短线助手</title>
  </head>
  <body>
    <div id="app"></div>
    <script type="module" src="/src/main.ts"></script>
  </body>
</html>
```

- [ ] **Step 4: Create frontend types**

Write `frontend/src/types.ts`:

```ts
export interface AnalysisRun {
  id: number
  trade_date: string
  generated_at: string
  market_note: string
}

export interface SectorPick {
  id: number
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
```

- [ ] **Step 5: Create API client**

Write `frontend/src/api/client.ts`:

```ts
import type { AnalysisRun, SectorPick, StockPick, TrackingBatch, TrackingDaily, WeightSuggestion } from '../types'

const API_BASE = 'http://127.0.0.1:8000/api'

export interface LatestAnalysisResponse {
  analysis: AnalysisRun | null
  sectors: SectorPick[]
  stocks: StockPick[]
}

export async function runAnalysis(tradeDate: string): Promise<{ analysis_run_id: number }> {
  const response = await fetch(`${API_BASE}/analysis/run?trade_date=${tradeDate}`, { method: 'POST' })
  if (!response.ok) throw new Error('生成分析失败')
  return response.json()
}

export async function getLatestAnalysis(): Promise<LatestAnalysisResponse> {
  const response = await fetch(`${API_BASE}/analysis/latest`)
  if (!response.ok) throw new Error('读取最新分析失败')
  return response.json()
}

export async function listTracking(): Promise<{ batches: TrackingBatch[] }> {
  const response = await fetch(`${API_BASE}/tracking`)
  if (!response.ok) throw new Error('读取跟踪批次失败')
  return response.json()
}

export async function getTrackingDetail(batchId: number): Promise<{ batch: TrackingBatch; rows: TrackingDaily[]; suggestions: WeightSuggestion[] }> {
  const response = await fetch(`${API_BASE}/tracking/${batchId}`)
  if (!response.ok) throw new Error('读取跟踪详情失败')
  return response.json()
}
```

- [ ] **Step 6: Create reusable components**

Write `frontend/src/components/ScoreTag.vue`:

```vue
<template>
  <el-tag :type="tagType" effect="dark">{{ value.toFixed(1) }}</el-tag>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ value: number }>()

const tagType = computed(() => {
  if (props.value >= 80) return 'success'
  if (props.value >= 50) return 'warning'
  return 'info'
})
</script>
```

Write `frontend/src/components/EmptyState.vue`:

```vue
<template>
  <el-empty :description="message" />
</template>

<script setup lang="ts">
defineProps<{ message: string }>()
</script>
```

- [ ] **Step 7: Create app shell and bootstrap**

Write `frontend/src/main.ts`:

```ts
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './styles.css'
import App from './App.vue'

createApp(App).use(ElementPlus).mount('#app')
```

Write `frontend/src/App.vue`:

```vue
<template>
  <el-container class="app-shell">
    <el-aside width="220px" class="sidebar">
      <h1>A股短线助手</h1>
      <el-menu :default-active="activeView" @select="activeView = $event">
        <el-menu-item index="radar">今日板块雷达</el-menu-item>
        <el-menu-item index="watchlist">5 支观察股</el-menu-item>
        <el-menu-item index="tracking">5 日跟踪</el-menu-item>
        <el-menu-item index="history">复盘记录</el-menu-item>
      </el-menu>
    </el-aside>
    <el-main>
      <SectorRadar v-if="activeView === 'radar'" />
      <Watchlist v-if="activeView === 'watchlist'" />
      <Tracking v-if="activeView === 'tracking'" />
      <ReviewHistory v-if="activeView === 'history'" />
    </el-main>
  </el-container>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import SectorRadar from './views/SectorRadar.vue'
import Watchlist from './views/Watchlist.vue'
import Tracking from './views/Tracking.vue'
import ReviewHistory from './views/ReviewHistory.vue'

const activeView = ref('radar')
</script>
```

Write `frontend/src/styles.css`:

```css
body {
  margin: 0;
  font-family: "Microsoft YaHei", "PingFang SC", Arial, sans-serif;
  background: #f5f7fb;
  color: #1f2937;
}

.app-shell {
  min-height: 100vh;
}

.sidebar {
  background: #ffffff;
  border-right: 1px solid #e5e7eb;
}

.sidebar h1 {
  margin: 0;
  padding: 20px 18px;
  font-size: 20px;
  font-weight: 700;
}

.page-title {
  margin: 0 0 16px;
  font-size: 22px;
}

.toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 16px;
}

.note {
  color: #64748b;
  line-height: 1.7;
}
```

- [ ] **Step 8: Verify frontend skeleton build**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\frontend
npm install
npm run build
```

Expected: build completes with no TypeScript errors.

---

### Task 8: Vue Pages for Analysis and Tracking

**Files:**
- Create: `frontend/src/views/SectorRadar.vue`
- Create: `frontend/src/views/Watchlist.vue`
- Create: `frontend/src/views/Tracking.vue`
- Create: `frontend/src/views/ReviewHistory.vue`

- [ ] **Step 1: Create sector radar page**

Write `frontend/src/views/SectorRadar.vue`:

```vue
<template>
  <section>
    <div class="toolbar">
      <h2 class="page-title">今日板块雷达</h2>
      <el-date-picker v-model="tradeDate" type="date" value-format="YYYY-MM-DD" />
      <el-button type="primary" @click="handleRun">更新分析</el-button>
    </div>
    <p class="note" v-if="latest.analysis">{{ latest.analysis.market_note }}</p>
    <EmptyState v-if="!latest.sectors.length" message="暂无板块分析，请先点击更新分析。" />
    <el-table v-else :data="latest.sectors" stripe>
      <el-table-column prop="name" label="板块" min-width="120" />
      <el-table-column label="评分" width="90">
        <template #default="{ row }"><ScoreTag :value="row.score" /></template>
      </el-table-column>
      <el-table-column prop="change_pct" label="涨跌幅%" width="110" />
      <el-table-column prop="rising_ratio" label="上涨比例" width="110" />
      <el-table-column prop="momentum_3d" label="3日强度" width="110" />
      <el-table-column prop="note" label="中文备注" min-width="360" />
    </el-table>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getLatestAnalysis, runAnalysis, type LatestAnalysisResponse } from '../api/client'
import EmptyState from '../components/EmptyState.vue'
import ScoreTag from '../components/ScoreTag.vue'

const tradeDate = ref(new Date().toISOString().slice(0, 10))
const latest = reactive<LatestAnalysisResponse>({ analysis: null, sectors: [], stocks: [] })

async function loadLatest() {
  Object.assign(latest, await getLatestAnalysis())
}

async function handleRun() {
  await runAnalysis(tradeDate.value)
  await loadLatest()
  ElMessage.success('盘后分析已生成')
}

onMounted(loadLatest)
</script>
```

- [ ] **Step 2: Create watchlist page**

Write `frontend/src/views/Watchlist.vue`:

```vue
<template>
  <section>
    <h2 class="page-title">5 支观察股</h2>
    <EmptyState v-if="!latest.stocks.length" message="暂无观察股，请先在今日板块雷达中生成分析。" />
    <el-table v-else :data="latest.stocks" stripe>
      <el-table-column prop="symbol" label="代码" width="100" />
      <el-table-column prop="name" label="名称" width="140" />
      <el-table-column prop="sector_name" label="板块" width="120" />
      <el-table-column label="评分" width="90">
        <template #default="{ row }"><ScoreTag :value="row.score" /></template>
      </el-table-column>
      <el-table-column prop="close" label="收盘价" width="100" />
      <el-table-column prop="change_pct" label="涨跌幅%" width="100" />
      <el-table-column prop="reasons" label="入选原因" min-width="320" />
      <el-table-column prop="risks" label="风险提示" min-width="260" />
      <el-table-column prop="invalidation" label="失效条件" min-width="320" />
    </el-table>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive } from 'vue'
import { getLatestAnalysis, type LatestAnalysisResponse } from '../api/client'
import EmptyState from '../components/EmptyState.vue'
import ScoreTag from '../components/ScoreTag.vue'

const latest = reactive<LatestAnalysisResponse>({ analysis: null, sectors: [], stocks: [] })

onMounted(async () => {
  Object.assign(latest, await getLatestAnalysis())
})
</script>
```

- [ ] **Step 3: Create tracking page**

Write `frontend/src/views/Tracking.vue`:

```vue
<template>
  <section>
    <h2 class="page-title">5 日跟踪</h2>
    <EmptyState v-if="!batches.length" message="暂无跟踪批次，生成观察股后会自动创建。" />
    <el-table v-else :data="batches" stripe @row-click="selectBatch">
      <el-table-column prop="id" label="批次" width="80" />
      <el-table-column prop="start_date" label="开始日期" width="120" />
      <el-table-column prop="status" label="状态" width="110" />
      <el-table-column prop="completed_on" label="完成日期" width="120" />
      <el-table-column prop="summary" label="复盘备注" min-width="360" />
    </el-table>

    <template v-if="selected">
      <h3>批次 {{ selected.id }} 明细</h3>
      <el-table :data="rows" stripe>
        <el-table-column prop="symbol" label="代码" width="100" />
        <el-table-column prop="trade_date" label="日期" width="120" />
        <el-table-column prop="cumulative_return" label="累计涨跌幅%" width="130" />
        <el-table-column prop="max_drawdown" label="最大回撤%" width="120" />
        <el-table-column prop="beat_sector" label="跑赢板块" width="100" />
        <el-table-column prop="beat_market" label="跑赢大盘" width="100" />
        <el-table-column prop="invalidated" label="触发失效" width="100" />
        <el-table-column prop="note" label="中文备注" min-width="320" />
      </el-table>

      <h3>权重修正建议</h3>
      <EmptyState v-if="!suggestions.length" message="暂无权重修正建议。" />
      <el-table v-else :data="suggestions" stripe>
        <el-table-column prop="factor" label="因子" width="140" />
        <el-table-column prop="direction" label="方向" width="100" />
        <el-table-column prop="confidence" label="置信度" width="100" />
        <el-table-column prop="reason" label="建议依据" min-width="420" />
        <el-table-column prop="status" label="状态" width="100" />
      </el-table>
    </template>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getTrackingDetail, listTracking } from '../api/client'
import type { TrackingBatch, TrackingDaily, WeightSuggestion } from '../types'
import EmptyState from '../components/EmptyState.vue'

const batches = ref<TrackingBatch[]>([])
const selected = ref<TrackingBatch | null>(null)
const rows = ref<TrackingDaily[]>([])
const suggestions = ref<WeightSuggestion[]>([])

async function loadBatches() {
  batches.value = (await listTracking()).batches
}

async function selectBatch(batch: TrackingBatch) {
  selected.value = batch
  const detail = await getTrackingDetail(batch.id)
  rows.value = detail.rows
  suggestions.value = detail.suggestions
}

onMounted(loadBatches)
</script>
```

- [ ] **Step 4: Create history page**

Write `frontend/src/views/ReviewHistory.vue`:

```vue
<template>
  <section>
    <h2 class="page-title">复盘记录</h2>
    <p class="note">第一版复盘记录通过“今日板块雷达”和“5 日跟踪”保存。这里展示最新一次分析摘要。</p>
    <EmptyState v-if="!latest.analysis" message="暂无复盘记录。" />
    <el-descriptions v-else :column="1" border>
      <el-descriptions-item label="分析日期">{{ latest.analysis.trade_date }}</el-descriptions-item>
      <el-descriptions-item label="生成时间">{{ latest.analysis.generated_at }}</el-descriptions-item>
      <el-descriptions-item label="市场备注">{{ latest.analysis.market_note }}</el-descriptions-item>
      <el-descriptions-item label="板块数量">{{ latest.sectors.length }}</el-descriptions-item>
      <el-descriptions-item label="观察股数量">{{ latest.stocks.length }}</el-descriptions-item>
    </el-descriptions>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive } from 'vue'
import { getLatestAnalysis, type LatestAnalysisResponse } from '../api/client'
import EmptyState from '../components/EmptyState.vue'

const latest = reactive<LatestAnalysisResponse>({ analysis: null, sectors: [], stocks: [] })

onMounted(async () => {
  Object.assign(latest, await getLatestAnalysis())
})
</script>
```

- [ ] **Step 5: Verify frontend pages build**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\frontend
npm run build
```

Expected: build completes with no TypeScript errors.

---

### Task 9: README and End-to-End Verification

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README**

Write `README.md`:

```markdown
# A股短线助手

个人自用的本地 Web App，用于盘后筛选 A 股强势板块、生成 5 支观察股、进行 5 个交易日跟踪，并给出半自动权重修正建议。

## 功能边界

- 输出观察名单和研究辅助信息，不构成投资建议。
- 第一版使用固定样例数据跑通功能，AkShare provider 已封装，后续可切换真实数据源。
- 第一版不连接券商账户，不做自动交易，不对外提供服务。

## 后端启动

```powershell
cd C:\Users\13646\Desktop\rich\backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[test]"
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

## 前端启动

```powershell
cd C:\Users\13646\Desktop\rich\frontend
npm install
npm run dev
```

浏览器访问：

```text
http://127.0.0.1:5173
```

## 测试

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m pytest -q
```

```powershell
cd C:\Users\13646\Desktop\rich\frontend
npm run build
```

## 中文显示

项目文件使用 UTF-8。PowerShell 查看中文时建议先执行：

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
```
```

- [ ] **Step 2: Run all backend tests**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m pytest -q
```

Expected: all backend tests pass.

- [ ] **Step 3: Build frontend**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\frontend
npm run build
```

Expected: Vite build succeeds.

- [ ] **Step 4: Start backend**

Run:

```powershell
cd C:\Users\13646\Desktop\rich\backend
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Expected: Uvicorn logs show the server is running at `http://127.0.0.1:8000`.

- [ ] **Step 5: Start frontend**

In a second terminal, run:

```powershell
cd C:\Users\13646\Desktop\rich\frontend
npm run dev
```

Expected: Vite logs show the app is running at `http://127.0.0.1:5173`.

- [ ] **Step 6: Manual browser verification**

Open `http://127.0.0.1:5173` and verify:

- The sidebar shows Chinese navigation without乱码.
- Clicking “更新分析” creates a new analysis.
- “今日板块雷达” shows 1-3 sectors.
- “5 支观察股” shows 5 stocks with 入选原因、风险提示、失效条件。
- “5 日跟踪” shows at least one tracking batch after analysis generation.

---

## Self-Review Notes

- Spec coverage: the plan covers backend data source abstraction, scoring, Chinese explanations, persistence, API routes, Vue 3 UI pages, 5-day tracking, semi-automatic weight suggestions, and verification commands.
- Placeholder scan: no placeholder markers or undefined implementation step names are intentionally left for later.
- Type consistency: backend API response shapes match the TypeScript interfaces in `frontend/src/types.ts`.
- Scope control: the plan uses fixture data for reliable MVP verification and keeps real AkShare access behind a provider wrapper. It does not add login, trading, commercial deployment, or automatic weight changes.
