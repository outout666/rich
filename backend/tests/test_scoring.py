from dataclasses import replace
from datetime import date

from app.data_sources.fixtures import FixtureMarketDataProvider
from app.services.explanations import (
    sector_note,
    stock_invalidation_text,
    stock_reasons_text,
)
from app.services.scoring import rank_sectors, rank_stocks, score_stock


TEST_TRADE_DATE = date(2026, 5, 29)


def test_sector_ranking_prefers_robot_sector_and_note_explains_strength() -> None:
    provider = FixtureMarketDataProvider()

    ranked = rank_sectors(provider.get_sector_snapshots(TEST_TRADE_DATE))

    assert ranked[0].snapshot.name == "机器人"
    assert "板块涨幅靠前" in sector_note(ranked[0])


def test_stock_ranking_filters_low_liquidity_and_st_risk() -> None:
    provider = FixtureMarketDataProvider()
    sectors = rank_sectors(provider.get_sector_snapshots(TEST_TRADE_DATE), limit=2)
    strong_sector_names = {sector.snapshot.name for sector in sectors}

    ranked = rank_stocks(provider.get_stock_snapshots(TEST_TRADE_DATE), strong_sector_names)
    symbols = {stock.snapshot.symbol for stock in ranked}

    assert len(ranked) == 5
    assert "000001" not in symbols
    assert "000002" not in symbols


def test_score_stock_uses_turnover_as_cny_without_unit_guessing() -> None:
    provider = FixtureMarketDataProvider()
    stock = next(
        stock
        for stock in provider.get_stock_snapshots(TEST_TRADE_DATE)
        if stock.symbol == "300001"
    )
    compact_turnover_stock = replace(stock, turnover=36.5)

    result = score_stock(compact_turnover_stock, {compact_turnover_stock.sector_name})

    assert result is None


def test_score_stock_filters_low_liquidity_and_st_samples_directly() -> None:
    provider = FixtureMarketDataProvider()
    stocks = provider.get_stock_snapshots(TEST_TRADE_DATE)
    low_liquidity = next(stock for stock in stocks if stock.symbol == "000001")
    st_stock = next(stock for stock in stocks if stock.symbol == "000002")

    assert low_liquidity.turnover < 50_000_000
    assert st_stock.is_st
    assert not st_stock.has_delisting_risk
    assert score_stock(low_liquidity, {low_liquidity.sector_name}) is None
    assert score_stock(st_stock, {st_stock.sector_name}) is None


def test_stock_explanation_contains_reason_and_invalidation_text() -> None:
    provider = FixtureMarketDataProvider()
    sectors = rank_sectors(provider.get_sector_snapshots(TEST_TRADE_DATE), limit=2)
    strong_sector_names = {sector.snapshot.name for sector in sectors}
    ranked = rank_stocks(provider.get_stock_snapshots(TEST_TRADE_DATE), strong_sector_names)

    explanation = stock_reasons_text(ranked[0])
    invalidation = stock_invalidation_text(ranked[0])

    assert "价格站上 5 日均线" in explanation
    assert "短线强度失效" in invalidation
