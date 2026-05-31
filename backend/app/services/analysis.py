from datetime import date, datetime

from sqlmodel import Session

from app.core.config import APP_TIMEZONE
from app.data_sources.base import MarketDataProvider
from app.db.models import AnalysisRun, SectorPick, StockPick, TrackingBatch
from app.services.explanations import (
    sector_note,
    stock_invalidation_text,
    stock_reasons_text,
    stock_risks_text,
)
from app.services.scoring import rank_sectors, rank_stocks


def create_daily_analysis(
    session: Session,
    provider: MarketDataProvider,
    trade_date: date,
) -> AnalysisRun:
    market = provider.get_market_snapshot(trade_date)
    sectors = rank_sectors(provider.get_sector_snapshots(trade_date))
    if not sectors:
        raise ValueError("没有可用于分析的板块数据。")

    strong_sector_names = {sector.snapshot.name for sector in sectors}
    stocks = rank_stocks(provider.get_stock_snapshots(trade_date), strong_sector_names)
    if not stocks:
        raise ValueError("今日无满足条件的观察股。")

    try:
        run = AnalysisRun(
            trade_date=trade_date,
            generated_at=datetime.now(APP_TIMEZONE),
            market_note=f"上证指数参考涨跌幅 {market.index_change_pct:+.2f}%。",
        )
        session.add(run)
        # 先写入分析批次，拿到主键后再关联板块、个股和跟踪批次。
        session.flush()
        assert run.id is not None

        for sector in sectors:
            snapshot = sector.snapshot
            session.add(
                SectorPick(
                    analysis_run_id=run.id,
                    name=snapshot.name,
                    score=sector.score,
                    change_pct=snapshot.change_pct,
                    turnover=snapshot.turnover,
                    rising_ratio=snapshot.rising_ratio,
                    momentum_3d=snapshot.momentum_3d,
                    note=sector_note(sector),
                )
            )

        for stock in stocks:
            snapshot = stock.snapshot
            session.add(
                StockPick(
                    analysis_run_id=run.id,
                    symbol=snapshot.symbol,
                    name=snapshot.name,
                    sector_name=snapshot.sector_name,
                    score=stock.score,
                    close=snapshot.close,
                    change_pct=snapshot.change_pct,
                    turnover=snapshot.turnover,
                    volume_ratio=snapshot.volume_ratio,
                    reasons=stock_reasons_text(stock),
                    risks=stock_risks_text(stock),
                    invalidation=stock_invalidation_text(stock),
                )
            )

        session.add(TrackingBatch(analysis_run_id=run.id, start_date=trade_date))
        session.commit()
    except Exception:
        # 写入阶段失败必须回滚，避免会话残留未提交的版本记录。
        session.rollback()
        raise
    session.refresh(run)
    return run
