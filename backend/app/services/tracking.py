from datetime import date

from sqlmodel import Session, select

from app.data_sources.base import MarketDataProvider
from app.db.models import StockPick, TrackingBatch, TrackingDaily, WeightSuggestion


def update_tracking_batch(
    session: Session,
    provider: MarketDataProvider,
    batch_id: int,
    trade_date: date,
) -> None:
    batch = session.get(TrackingBatch, batch_id)
    if batch is None:
        raise ValueError("跟踪批次不存在。")

    picks = session.exec(
        select(StockPick).where(StockPick.analysis_run_id == batch.analysis_run_id)
    ).all()
    current_stocks = {
        stock.symbol: stock for stock in provider.get_stock_snapshots(trade_date)
    }
    market = provider.get_market_snapshot(trade_date)

    try:
        for pick in picks:
            current = current_stocks.get(pick.symbol)
            if current is None:
                continue

            existing = session.exec(
                select(TrackingDaily).where(
                    TrackingDaily.batch_id == batch_id,
                    TrackingDaily.symbol == pick.symbol,
                    TrackingDaily.trade_date == trade_date,
                )
            ).first()

            cumulative_return = (current.close - pick.close) / pick.close * 100
            prior_returns = session.exec(
                select(TrackingDaily.cumulative_return).where(
                    TrackingDaily.batch_id == batch_id,
                    TrackingDaily.symbol == pick.symbol,
                    TrackingDaily.trade_date != trade_date,
                )
            ).all()
            observed_returns = [*prior_returns, cumulative_return]
            max_gain = max(observed_returns)
            max_drawdown = min(0.0, min(observed_returns))
            invalidated = (not current.above_ma5) or current.change_pct < -4
            basis_still_valid = (
                current.sector_name == pick.sector_name
                and current.volume_ratio >= 1.0
                and not invalidated
            )
            basis_note = (
                "原始依据仍然成立。"
                if basis_still_valid
                else "原始依据减弱或失效，需要降低观察优先级。"
            )
            # 当前数据源只提供当日指数涨跌和 3 日相对强度，这里记录的是代理判断，
            # 不是完整 5 日跟踪期结束后的真实跑赢市场/板块统计。
            beat_sector_proxy = current.relative_strength_3d > 0
            beat_market_proxy = cumulative_return > market.index_change_pct
            note = (
                f"{basis_note} 累计收益 {cumulative_return:+.2f}%，"
                f"相对强度代理 {current.relative_strength_3d:+.2f}，"
                f"跑赢市场代理 {beat_market_proxy}。"
            )

            row = existing or TrackingDaily(
                batch_id=batch_id,
                symbol=pick.symbol,
                trade_date=trade_date,
                close=current.close,
                cumulative_return=0.0,
                max_gain=0.0,
                max_drawdown=0.0,
                beat_sector=False,
                beat_market=False,
                invalidated=False,
                basis_still_valid=False,
                note="",
            )
            row.close = current.close
            row.cumulative_return = round(cumulative_return, 2)
            row.max_gain = round(max_gain, 2)
            row.max_drawdown = round(max_drawdown, 2)
            row.beat_sector = beat_sector_proxy
            row.beat_market = beat_market_proxy
            row.invalidated = invalidated
            row.basis_still_valid = basis_still_valid
            row.note = note
            session.add(row)

        session.commit()
    except Exception:
        # 服务函数负责提交，写入失败时必须回滚，避免会话残留半成品。
        session.rollback()
        raise


def complete_batch_if_ready(
    session: Session,
    batch_id: int,
    minimum_records: int = 25,
) -> list[WeightSuggestion]:
    batch = session.get(TrackingBatch, batch_id)
    if batch is None:
        raise ValueError("跟踪批次不存在。")

    records = session.exec(
        select(TrackingDaily).where(TrackingDaily.batch_id == batch_id)
    ).all()

    try:
        existing_suggestions = session.exec(
            select(WeightSuggestion).where(WeightSuggestion.batch_id == batch_id)
        ).all()
        if batch.status == "completed":
            # 完成后的重复调用只读已有建议，避免删除用户已接受/拒绝的状态。
            return existing_suggestions

        distinct_trade_dates = {record.trade_date for record in records}
        if len(records) < minimum_records or len(distinct_trade_dates) < 5:
            batch.summary = "样本数量不足，暂不建议调整权重，仅记录观察结果。"
            session.add(batch)
            session.commit()
            return []

        # 无数据库唯一约束时，顺序执行完成流程并先清理未完成批次的旧建议，保持幂等。
        for suggestion in existing_suggestions:
            session.delete(suggestion)

        invalidated_count = sum(1 for record in records if record.invalidated)
        beat_sector_count = sum(1 for record in records if record.beat_sector)
        suggestions: list[WeightSuggestion] = []

        if beat_sector_count >= len(records) * 0.6:
            suggestions.append(
                WeightSuggestion(
                    batch_id=batch_id,
                    factor="相对强度",
                    direction="up",
                    confidence="medium",
                    reason="多数观察记录跑赢所属板块，建议小幅提高相对强度权重。",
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
        batch.completed_on = max(record.trade_date for record in records)
        batch.summary = "已完成 5 个交易日跟踪，系统生成半自动权重修正建议。"
        session.add(batch)
        for suggestion in suggestions:
            session.add(suggestion)

        session.commit()
        return suggestions
    except Exception:
        # 服务函数负责提交，写入失败时必须回滚，避免会话残留半成品。
        session.rollback()
        raise
