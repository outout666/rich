from datetime import date, datetime, timedelta

import pytest

from app.core.config import APP_TIMEZONE
from app.data_sources.akshare_provider import AkShareMarketDataProvider
from app.data_sources.fixtures import FixtureMarketDataProvider

TEST_TRADE_DATE = date(2026, 5, 29)


def test_fixture_provider_returns_robot_sector_with_positive_change_pct():
    provider = FixtureMarketDataProvider()

    sectors = provider.get_sector_snapshots(TEST_TRADE_DATE)
    robot_sector = next(sector for sector in sectors if sector.name == "机器人")

    assert robot_sector.trade_date == TEST_TRADE_DATE
    assert robot_sector.change_pct > 0


def test_fixture_provider_contains_st_risk_and_low_liquidity_samples():
    provider = FixtureMarketDataProvider()

    stocks = provider.get_stock_snapshots(TEST_TRADE_DATE)

    assert all(stock.trade_date == TEST_TRADE_DATE for stock in stocks)
    assert any(stock.name == "ST风险样例" and stock.is_st for stock in stocks)
    assert any(stock.name == "低流动样例" and 1_000_000 <= stock.turnover < 50_000_000 for stock in stocks)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_akshare_number_converts_nan_and_infinity_to_zero(value):
    assert AkShareMarketDataProvider._number(value) == 0.0


def test_akshare_confirmed_trade_date_accepts_matching_latest_index_date():
    requested_date = date(2026, 5, 29)

    AkShareMarketDataProvider._ensure_confirmed_trade_date(requested_date, "2026-05-29")


@pytest.mark.parametrize("latest_index_date", ["2026-05-29", None, ""])
def test_akshare_confirmed_trade_date_rejects_unconfirmed_latest_index_date(latest_index_date):
    requested_date = date(2026, 5, 30)

    with pytest.raises(ValueError, match="仅支持已确认的最新交易日数据"):
        AkShareMarketDataProvider._ensure_confirmed_trade_date(requested_date, latest_index_date)


@pytest.mark.parametrize(
    "method_name",
    ["get_market_snapshot", "get_sector_snapshots", "get_stock_snapshots"],
)
def test_akshare_provider_rejects_historical_trade_date_without_network(method_name):
    provider = AkShareMarketDataProvider()
    historical_date = datetime.now(APP_TIMEZONE).date() - timedelta(days=1)

    with pytest.raises(ValueError, match="仅支持已确认的最新交易日数据"):
        getattr(provider, method_name)(historical_date)
