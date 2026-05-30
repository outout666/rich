import math
from datetime import date, datetime
from typing import Any

from app.core.config import APP_TIMEZONE
from app.data_sources.base import MarketSnapshot, SectorSnapshot, StockSnapshot


class AkShareMarketDataProvider:
    def __init__(self, index_symbol: str = "sh000001") -> None:
        self.index_symbol = index_symbol

    def get_market_snapshot(self, trade_date: date) -> MarketSnapshot:
        self._ensure_current_calendar_date(trade_date)

        import akshare as ak

        index_daily = ak.stock_zh_index_daily(symbol=self.index_symbol)
        self._ensure_confirmed_trade_date(trade_date, self._latest_index_date(index_daily))

        latest = index_daily.iloc[-1]
        previous = index_daily.iloc[-2]
        index_change_pct = (self._number(latest["close"]) - self._number(previous["close"])) / self._number(
            previous["close"]
        ) * 100

        return MarketSnapshot(
            trade_date=trade_date,
            index_change_pct=index_change_pct,
        )

    def get_sector_snapshots(self, trade_date: date) -> list[SectorSnapshot]:
        self._ensure_current_calendar_date(trade_date)

        import akshare as ak

        self._ensure_latest_trade_date(ak, trade_date)
        sector_rows = ak.stock_board_industry_name_em()
        snapshots: list[SectorSnapshot] = []

        for _, row in sector_rows.iterrows():
            rising_count = self._number(row.get("上涨家数"))
            falling_count = self._number(row.get("下跌家数"))
            total_count = rising_count + falling_count

            snapshots.append(
                SectorSnapshot(
                    trade_date=trade_date,
                    name=str(row.get("板块名称", "")),
                    change_pct=self._number(row.get("涨跌幅")),
                    turnover=self._number(row.get("成交额")),
                    rising_ratio=rising_count / total_count if total_count else 0,
                    # 简单现货接口不提供 3 日动量，真实评分前应补充历史行情。
                    momentum_3d=0.0,
                )
            )

        return snapshots

    def get_stock_snapshots(self, trade_date: date) -> list[StockSnapshot]:
        self._ensure_current_calendar_date(trade_date)

        import akshare as ak

        self._ensure_latest_trade_date(ak, trade_date)
        stock_rows = ak.stock_zh_a_spot_em()
        snapshots: list[StockSnapshot] = []

        for _, row in stock_rows.iterrows():
            name = str(row.get("名称", ""))

            snapshots.append(
                StockSnapshot(
                    trade_date=trade_date,
                    symbol=str(row.get("代码", "")),
                    name=name,
                    # 简单现货接口不提供行业归属，真实评分前应补充板块映射。
                    sector_name="",
                    close=self._number(row.get("最新价")),
                    change_pct=self._number(row.get("涨跌幅")),
                    turnover=self._number(row.get("成交额")),
                    turnover_rate=self._number(row.get("换手率")),
                    volume_ratio=self._number(row.get("量比")),
                    # 简单现货接口不提供 3 日相对强度，真实评分前应补充历史行情。
                    relative_strength_3d=0.0,
                    # 简单现货接口不提供均线/突破/连续一字板，使用保守默认值。
                    above_ma5=False,
                    breakout=False,
                    is_st="ST" in name.upper(),
                    has_delisting_risk="退" in name,
                    one_line_limit_up_days=0,
                )
            )

        return snapshots

    def _ensure_latest_trade_date(self, ak: Any, trade_date: date) -> None:
        index_daily = ak.stock_zh_index_daily(symbol=self.index_symbol)
        self._ensure_confirmed_trade_date(trade_date, self._latest_index_date(index_daily))

    @classmethod
    def _ensure_confirmed_trade_date(cls, trade_date: date, latest_index_date: Any) -> None:
        confirmed_trade_date = cls._parse_date(latest_index_date)
        if confirmed_trade_date != trade_date:
            cls._raise_unconfirmed_trade_date(trade_date, confirmed_trade_date)

    @classmethod
    def _ensure_current_calendar_date(cls, trade_date: date) -> None:
        today = datetime.now(APP_TIMEZONE).date()
        if trade_date != today:
            cls._raise_unconfirmed_trade_date(trade_date, None)

    @staticmethod
    def _latest_index_date(index_daily: Any) -> Any:
        if getattr(index_daily, "empty", False):
            return None

        try:
            latest = index_daily.iloc[-1]
        except (IndexError, AttributeError):
            return None

        for field_name in ("date", "日期"):
            try:
                if field_name in index_daily.columns:
                    return latest.get(field_name)
            except AttributeError:
                break

        try:
            return index_daily.index[-1]
        except (IndexError, AttributeError):
            return None

    @staticmethod
    def _parse_date(value: Any) -> date | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value

        text = str(value).strip()
        if not text:
            return None

        for date_format in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
            try:
                return datetime.strptime(text[:10], date_format).date()
            except ValueError:
                continue
        return None

    @staticmethod
    def _raise_unconfirmed_trade_date(trade_date: date, latest_trade_date: date | None) -> None:
        latest_text = latest_trade_date.isoformat() if latest_trade_date else "无法确认"
        raise ValueError(
            f"当前 AkShare 数据源仅支持已确认的最新交易日数据；请求日期 {trade_date}，"
            f"最新可确认交易日 {latest_text}。请在最新交易日使用对应日期，或切换到历史数据源。"
        )

    @staticmethod
    def _number(value: Any) -> float:
        if value is None:
            return 0.0
        try:
            number = float(value)
        except (TypeError, ValueError):
            return 0.0
        return number if math.isfinite(number) else 0.0
