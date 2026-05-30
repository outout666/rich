from app.services.scoring import SectorScore, StockScore


def sector_note(score: SectorScore) -> str:
    sector = score.snapshot
    notes: list[str] = []

    if sector.change_pct > 3:
        notes.append("板块涨幅靠前，短线资金关注度较高。")
    if sector.rising_ratio > 0.7:
        notes.append("板块内上涨家数占比较高，说明资金共振较好。")
    if sector.momentum_3d > 3:
        notes.append("近 3 日延续强于大盘，热度有连续性。")
    if sector.change_pct > 6:
        notes.append("短期涨幅偏高，追高风险增加。")
    if sector.rising_ratio < 0.45:
        notes.append("板块内部分化明显，持续性需要继续观察。")

    if not notes:
        notes.append("板块表现中性，暂不作为优先观察方向。")

    return "".join(notes)


def stock_reasons_text(score: StockScore) -> str:
    if score.reasons:
        return "".join(score.reasons)
    return "入选主要来自所属板块强势和综合评分靠前。"


def stock_risks_text(score: StockScore) -> str:
    if score.risks:
        return "".join(score.risks)
    return "暂未触发硬性风险过滤，但仍需关注盘中回撤和板块持续性。"


def stock_invalidation_text(score: StockScore) -> str:
    stock = score.snapshot
    return (
        "跌破 5 日均线且成交额明显萎缩，短线强度失效。"
        f"所属板块{stock.sector_name}跌出强势榜前 5，个股观察优先级降低。"
    )
