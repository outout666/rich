from dataclasses import dataclass

from app.data_sources.base import SectorSnapshot, StockSnapshot


SECTOR_CHANGE_WEIGHT = 8
SECTOR_TURNOVER_SCORE_CAP = 12
SECTOR_RISING_RATIO_WEIGHT = 20
SECTOR_MOMENTUM_3D_WEIGHT = 4
SECTOR_OVERHEAT_CHANGE_PCT = 6
SECTOR_OVERHEAT_PENALTY = 8
SECTOR_WEAK_RISING_RATIO = 0.45
SECTOR_WEAK_RISING_RATIO_PENALTY = 10

STOCK_MIN_TURNOVER_CNY = 50_000_000
STOCK_LIMIT_UP_REJECT_DAYS = 2
STOCK_CHANGE_WEIGHT = 5
STOCK_TURNOVER_SCORE_CAP = 10
STOCK_TURNOVER_RATE_WEIGHT = 1.5
STOCK_VOLUME_RATIO_WEIGHT = 6
STOCK_RELATIVE_STRENGTH_3D_WEIGHT = 4
STOCK_ABOVE_MA5_BONUS = 8
STOCK_BREAKOUT_BONUS = 10
STOCK_OVERHEAT_CHANGE_PCT = 9
STOCK_OVERHEAT_PENALTY = 8
STOCK_ACTIVE_VOLUME_RATIO = 1.5
STOCK_STRONG_RELATIVE_STRENGTH_3D = 2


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
    score += snapshot.change_pct * SECTOR_CHANGE_WEIGHT
    score += min(snapshot.turnover, SECTOR_TURNOVER_SCORE_CAP)
    score += snapshot.rising_ratio * SECTOR_RISING_RATIO_WEIGHT
    score += snapshot.momentum_3d * SECTOR_MOMENTUM_3D_WEIGHT

    if snapshot.change_pct > SECTOR_OVERHEAT_CHANGE_PCT:
        score -= SECTOR_OVERHEAT_PENALTY
    if snapshot.rising_ratio < SECTOR_WEAK_RISING_RATIO:
        score -= SECTOR_WEAK_RISING_RATIO_PENALTY

    return SectorScore(snapshot=snapshot, score=round(score, 2))


def rank_sectors(sectors: list[SectorSnapshot], limit: int = 3) -> list[SectorScore]:
    scored = [score_sector(sector) for sector in sectors]
    return sorted(scored, key=lambda sector: sector.score, reverse=True)[:limit]


def score_stock(stock: StockSnapshot, strong_sector_names: set[str]) -> StockScore | None:
    if stock.sector_name not in strong_sector_names:
        return None
    if stock.is_st or stock.has_delisting_risk:
        return None
    if stock.turnover < STOCK_MIN_TURNOVER_CNY:
        return None
    if stock.one_line_limit_up_days >= STOCK_LIMIT_UP_REJECT_DAYS:
        return None

    reasons: list[str] = []
    risks: list[str] = []

    score = 0.0
    score += stock.change_pct * STOCK_CHANGE_WEIGHT
    score += min(stock.turnover / STOCK_MIN_TURNOVER_CNY, STOCK_TURNOVER_SCORE_CAP)
    score += stock.turnover_rate * STOCK_TURNOVER_RATE_WEIGHT
    score += stock.volume_ratio * STOCK_VOLUME_RATIO_WEIGHT
    score += stock.relative_strength_3d * STOCK_RELATIVE_STRENGTH_3D_WEIGHT

    if stock.above_ma5:
        score += STOCK_ABOVE_MA5_BONUS
        reasons.append("价格站上 5 日均线，短线趋势保持较强。")
    else:
        risks.append("价格未站上 5 日均线，趋势确认度不足。")

    if stock.breakout:
        score += STOCK_BREAKOUT_BONUS
        reasons.append("出现放量突破特征，资金关注度提升。")

    if stock.change_pct > STOCK_OVERHEAT_CHANGE_PCT:
        score -= STOCK_OVERHEAT_PENALTY
        risks.append("当日涨幅过高，追高回撤风险增加。")

    if stock.volume_ratio >= STOCK_ACTIVE_VOLUME_RATIO:
        reasons.append("量比较高，成交活跃度优于常态。")

    if stock.relative_strength_3d > STOCK_STRONG_RELATIVE_STRENGTH_3D:
        reasons.append("近 3 日相对强度较好，表现强于同类标的。")

    return StockScore(
        snapshot=stock,
        score=round(score, 2),
        reasons=reasons,
        risks=risks,
    )


def rank_stocks(
    stocks: list[StockSnapshot],
    strong_sector_names: set[str],
    limit: int = 5,
) -> list[StockScore]:
    scored = [score_stock(stock, strong_sector_names) for stock in stocks]
    valid = [stock for stock in scored if stock is not None]
    return sorted(valid, key=lambda stock: stock.score, reverse=True)[:limit]
