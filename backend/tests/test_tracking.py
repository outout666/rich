from datetime import date, timedelta

import pytest
from sqlmodel import select

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.db.models import TrackingBatch, TrackingDaily, WeightSuggestion
from app.services.analysis import create_daily_analysis
from app.services.tracking import complete_batch_if_ready, update_tracking_batch


TEST_TRADE_DATE = date(2026, 5, 29)


def _latest_batch(memory_session) -> TrackingBatch:
    batch = memory_session.exec(select(TrackingBatch)).one()
    assert batch.id is not None
    return batch


def test_update_tracking_batch_records_daily_rows(memory_session) -> None:
    provider = FixtureMarketDataProvider()
    create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)
    batch = _latest_batch(memory_session)

    update_tracking_batch(memory_session, provider, batch.id, date(2026, 6, 1))

    rows = memory_session.exec(
        select(TrackingDaily)
        .where(TrackingDaily.batch_id == batch.id)
        .order_by(TrackingDaily.symbol)
    ).all()

    assert len(rows) == 5
    assert all(row.trade_date == date(2026, 6, 1) for row in rows)
    assert all(row.close > 0 for row in rows)
    assert all("累计收益" in row.note for row in rows)


def test_update_tracking_batch_pins_fixture_row_calculations(memory_session) -> None:
    provider = FixtureMarketDataProvider()
    create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)
    batch = _latest_batch(memory_session)

    update_tracking_batch(memory_session, provider, batch.id, date(2026, 6, 1))

    row = memory_session.exec(
        select(TrackingDaily).where(
            TrackingDaily.batch_id == batch.id,
            TrackingDaily.symbol == "300001",
        )
    ).one()

    assert row.cumulative_return == 0.0
    assert row.max_gain == 0.0
    assert row.max_drawdown == 0.0
    assert row.invalidated is False
    assert row.basis_still_valid is True
    assert row.beat_sector is True
    assert row.beat_market is False


def test_update_tracking_batch_rejects_missing_batch(memory_session) -> None:
    with pytest.raises(ValueError, match="跟踪批次不存在。"):
        update_tracking_batch(
            memory_session,
            FixtureMarketDataProvider(),
            batch_id=999,
            trade_date=date(2026, 6, 1),
        )


def test_update_tracking_batch_does_not_duplicate_existing_daily_rows(
    memory_session,
) -> None:
    provider = FixtureMarketDataProvider()
    create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)
    batch = _latest_batch(memory_session)

    update_tracking_batch(memory_session, provider, batch.id, date(2026, 6, 1))
    update_tracking_batch(memory_session, provider, batch.id, date(2026, 6, 1))

    rows = memory_session.exec(
        select(TrackingDaily).where(TrackingDaily.batch_id == batch.id)
    ).all()

    assert len(rows) == 5


def test_complete_batch_if_ready_with_one_day_returns_no_suggestions(
    memory_session,
) -> None:
    provider = FixtureMarketDataProvider()
    create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)
    batch = _latest_batch(memory_session)
    update_tracking_batch(memory_session, provider, batch.id, date(2026, 6, 1))

    suggestions = complete_batch_if_ready(memory_session, batch.id)

    memory_session.refresh(batch)
    assert suggestions == []
    assert "样本数量不足" in batch.summary


def test_complete_batch_if_ready_requires_five_distinct_trade_dates(
    memory_session,
) -> None:
    provider = FixtureMarketDataProvider()
    create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)
    batch = _latest_batch(memory_session)

    for index in range(25):
        memory_session.add(
            TrackingDaily(
                batch_id=batch.id,
                symbol=f"T{index:03d}",
                trade_date=TEST_TRADE_DATE + timedelta(days=index % 4 + 1),
                close=10.0,
                cumulative_return=1.0,
                max_gain=1.0,
                max_drawdown=0.0,
                beat_sector=True,
                beat_market=True,
                invalidated=False,
                basis_still_valid=True,
                note="测试记录",
            )
        )
    memory_session.commit()

    suggestions = complete_batch_if_ready(memory_session, batch.id)

    memory_session.refresh(batch)
    assert suggestions == []
    assert batch.status == "active"
    assert "样本数量不足" in batch.summary
    assert batch.completed_on is None


def test_complete_batch_if_ready_rejects_missing_batch(memory_session) -> None:
    with pytest.raises(ValueError, match="跟踪批次不存在。"):
        complete_batch_if_ready(memory_session, batch_id=999)


def test_five_updates_then_complete_creates_pending_weight_suggestions(
    memory_session,
) -> None:
    provider = FixtureMarketDataProvider()
    create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)
    batch = _latest_batch(memory_session)

    for offset in range(5):
        update_tracking_batch(
            memory_session,
            provider,
            batch.id,
            TEST_TRADE_DATE + timedelta(days=offset + 1),
        )

    suggestions = complete_batch_if_ready(memory_session, batch.id)
    stored = memory_session.exec(
        select(WeightSuggestion).where(WeightSuggestion.batch_id == batch.id)
    ).all()

    memory_session.refresh(batch)
    assert len(suggestions) >= 1
    assert len(stored) == len(suggestions)
    assert {suggestion.status for suggestion in stored} == {"pending"}
    assert batch.status == "completed"
    assert batch.completed_on == TEST_TRADE_DATE + timedelta(days=5)
    assert "半自动权重修正建议" in batch.summary


def test_complete_batch_if_ready_returns_existing_completed_suggestions(
    memory_session,
) -> None:
    provider = FixtureMarketDataProvider()
    create_daily_analysis(memory_session, provider, TEST_TRADE_DATE)
    batch = _latest_batch(memory_session)

    for offset in range(5):
        update_tracking_batch(
            memory_session,
            provider,
            batch.id,
            TEST_TRADE_DATE + timedelta(days=offset + 1),
        )

    complete_batch_if_ready(memory_session, batch.id)
    stored = memory_session.exec(
        select(WeightSuggestion).where(WeightSuggestion.batch_id == batch.id)
    ).all()
    stored[0].status = "accepted"
    memory_session.add(stored[0])
    memory_session.commit()

    suggestions = complete_batch_if_ready(memory_session, batch.id)
    stored_after = memory_session.exec(
        select(WeightSuggestion).where(WeightSuggestion.batch_id == batch.id)
    ).all()

    assert len(suggestions) == len(stored)
    assert len(stored_after) == len(stored)
    assert "accepted" in {suggestion.status for suggestion in suggestions}
    assert "accepted" in {suggestion.status for suggestion in stored_after}
