from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass(frozen=True)
class SectorSnapshot:
    """Sector market data.

    change_pct and momentum_3d are percentage points, for example 3.5 means
    +3.5%. turnover is the provider's raw currency amount, currently expected
    in 100 million CNY when using AkShare Eastmoney board data. rising_ratio is
    normalized to 0..1, where 1 means all counted constituents are rising.
    """

    trade_date: date
    name: str
    change_pct: float
    turnover: float
    rising_ratio: float
    momentum_3d: float


@dataclass(frozen=True)
class StockSnapshot:
    """Stock market data.

    close is the latest traded price in CNY. change_pct, turnover_rate, and
    relative_strength_3d are percentage points, for example 3.5 means +3.5%.
    turnover is the provider's raw currency amount, currently expected in CNY
    when using AkShare Eastmoney A-share spot data. volume_ratio is a multiple
    where 1.0 means normal relative volume. one_line_limit_up_days is a count
    of consecutive one-line limit-up trading days and is never negative.
    """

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
    """Market index data. index_change_pct is percentage points."""

    trade_date: date
    index_change_pct: float


class MarketDataProvider(Protocol):
    def get_market_snapshot(self, trade_date: date) -> MarketSnapshot:
        ...

    def get_sector_snapshots(self, trade_date: date) -> list[SectorSnapshot]:
        ...

    def get_stock_snapshots(self, trade_date: date) -> list[StockSnapshot]:
        ...
