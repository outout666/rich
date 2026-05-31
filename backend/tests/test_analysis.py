from datetime import date

import pytest
from sqlmodel import select

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.db.models import AnalysisRun, SectorPick, StockPick, TrackingBatch
from app.services import analysis
from app.services.analysis import create_daily_analysis


TEST_TRADE_DATE = date(2026, 5, 29)


def test_create_daily_analysis_persists_fixture_provider_results(memory_session) -> None:
    provider = FixtureMarketDataProvider()

    run = create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)

    persisted_run = memory_session.get(AnalysisRun, run.id)
    assert persisted_run is not None
    assert persisted_run.market_note.startswith("上证指数")

    sectors = memory_session.exec(
        select(SectorPick).where(SectorPick.analysis_run_id == run.id)
    ).all()
    stocks = memory_session.exec(
        select(StockPick)
        .where(StockPick.analysis_run_id == run.id)
        .order_by(StockPick.score.desc())
    ).all()
    batches = memory_session.exec(
        select(TrackingBatch).where(TrackingBatch.analysis_run_id == run.id)
    ).all()

    assert len(sectors) == 3
    assert len(stocks) == 5
    assert len(batches) == 1
    assert all(sector.analysis_run_id == run.id for sector in sectors)
    assert all(stock.analysis_run_id == run.id for stock in stocks)
    assert batches[0].analysis_run_id == run.id
    assert batches[0].start_date == TEST_TRADE_DATE
    assert stocks[0].reasons.endswith("。")


def test_create_daily_analysis_rolls_back_post_flush_failure(
    memory_session, monkeypatch
) -> None:
    def raise_after_run_flush(score):
        raise RuntimeError("boom after analysis run flush")

    monkeypatch.setattr(analysis, "stock_reasons_text", raise_after_run_flush)

    with pytest.raises(RuntimeError, match="boom after analysis run flush"):
        create_daily_analysis(
            memory_session, FixtureMarketDataProvider(), TEST_TRADE_DATE
        )

    assert memory_session.exec(select(AnalysisRun)).all() == []
    assert memory_session.exec(select(SectorPick)).all() == []
    assert memory_session.exec(select(StockPick)).all() == []
    assert memory_session.exec(select(TrackingBatch)).all() == []

    monkeypatch.undo()
    rerun = create_daily_analysis(
        memory_session, FixtureMarketDataProvider(), TEST_TRADE_DATE
    )
    assert rerun.id is not None


def test_create_daily_analysis_allows_duplicate_trade_date_versions(
    memory_session,
) -> None:
    first_run = create_daily_analysis(
        memory_session, FixtureMarketDataProvider(), TEST_TRADE_DATE
    )
    second_run = create_daily_analysis(
        memory_session, FixtureMarketDataProvider(), TEST_TRADE_DATE
    )

    runs = memory_session.exec(
        select(AnalysisRun).where(AnalysisRun.trade_date == TEST_TRADE_DATE)
    ).all()

    assert first_run.id != second_run.id
    assert len(runs) == 2


def test_create_daily_analysis_rejects_empty_sector_data(memory_session) -> None:
    class EmptySectorProvider(FixtureMarketDataProvider):
        def get_sector_snapshots(self, trade_date: date):
            return []

    with pytest.raises(ValueError, match="没有可用于分析的板块数据。"):
        create_daily_analysis(memory_session, EmptySectorProvider(), TEST_TRADE_DATE)


def test_create_daily_analysis_rejects_empty_stock_data(memory_session) -> None:
    class EmptyStockProvider(FixtureMarketDataProvider):
        def get_stock_snapshots(self, trade_date: date):
            return []

    with pytest.raises(ValueError, match="今日无满足条件的观察股。"):
        create_daily_analysis(memory_session, EmptyStockProvider(), TEST_TRADE_DATE)
