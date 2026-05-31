from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import SQLModel, Session, select

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.db.models import (
    AnalysisRun,
    SectorPick,
    StockPick,
    TrackingBatch,
    TrackingDaily,
    WeightSuggestion,
)
from app.db.session import get_session
from app.services.analysis import create_daily_analysis
from app.services.tracking import complete_batch_if_ready, update_tracking_batch

router = APIRouter(prefix="/api")
TRACKING_BATCH_NOT_FOUND = "跟踪批次不存在。"


def _serialize_model(model: SQLModel) -> dict[str, object]:
    return model.model_dump(mode="json")


def _tracking_not_found() -> HTTPException:
    return HTTPException(status_code=404, detail=TRACKING_BATCH_NOT_FOUND)


@router.post("/analysis/run")
def run_analysis(
    trade_date: date,
    session: Session = Depends(get_session),
) -> dict[str, int | None]:
    # MVP 阶段固定使用夹具数据源，便于接口先稳定联调。
    run = create_daily_analysis(session, FixtureMarketDataProvider(), trade_date)
    return {"analysis_run_id": run.id}


@router.get("/analysis/latest")
def latest_analysis(session: Session = Depends(get_session)) -> dict[str, object]:
    run = session.exec(
        select(AnalysisRun).order_by(
            AnalysisRun.generated_at.desc(),
            AnalysisRun.id.desc(),
        )
    ).first()
    if run is None:
        # 没有分析记录时返回空集合，前端可直接渲染空态。
        return {"analysis": None, "sectors": [], "stocks": []}

    sectors = session.exec(
        select(SectorPick)
        .where(SectorPick.analysis_run_id == run.id)
        .order_by(SectorPick.score.desc())
    ).all()
    stocks = session.exec(
        select(StockPick)
        .where(StockPick.analysis_run_id == run.id)
        .order_by(StockPick.score.desc())
    ).all()
    return {
        "analysis": _serialize_model(run),
        "sectors": [_serialize_model(sector) for sector in sectors],
        "stocks": [_serialize_model(stock) for stock in stocks],
    }


@router.get("/tracking")
def list_tracking_batches(session: Session = Depends(get_session)) -> dict[str, object]:
    batches = session.exec(
        select(TrackingBatch).order_by(TrackingBatch.id.desc())
    ).all()
    return {"batches": [_serialize_model(batch) for batch in batches]}


@router.post("/tracking/{batch_id}/update")
def update_tracking(
    batch_id: int,
    trade_date: date,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    try:
        update_tracking_batch(
            session,
            FixtureMarketDataProvider(),
            batch_id,
            trade_date,
        )
    except ValueError as exc:
        if str(exc) == TRACKING_BATCH_NOT_FOUND:
            raise _tracking_not_found() from exc
        raise
    return {"status": "updated"}


@router.post("/tracking/{batch_id}/complete")
def complete_tracking(
    batch_id: int,
    session: Session = Depends(get_session),
) -> dict[str, object]:
    try:
        suggestions = complete_batch_if_ready(session, batch_id)
    except ValueError as exc:
        if str(exc) == TRACKING_BATCH_NOT_FOUND:
            raise _tracking_not_found() from exc
        raise
    return {
        "suggestions": [_serialize_model(suggestion) for suggestion in suggestions]
    }


@router.get("/tracking/{batch_id}")
def get_tracking_batch(
    batch_id: int,
    session: Session = Depends(get_session),
) -> dict[str, object]:
    batch = session.get(TrackingBatch, batch_id)
    if batch is None:
        raise _tracking_not_found()

    rows = session.exec(
        select(TrackingDaily)
        .where(TrackingDaily.batch_id == batch_id)
        .order_by(TrackingDaily.trade_date, TrackingDaily.symbol)
    ).all()
    suggestions = session.exec(
        select(WeightSuggestion)
        .where(WeightSuggestion.batch_id == batch_id)
        .order_by(WeightSuggestion.id)
    ).all()
    return {
        "batch": _serialize_model(batch),
        "rows": [_serialize_model(row) for row in rows],
        "suggestions": [_serialize_model(suggestion) for suggestion in suggestions],
    }
