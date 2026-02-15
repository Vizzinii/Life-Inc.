from dataclasses import dataclass
from typing import Mapping

from life_inc.core.models import Period, Rating, Report


@dataclass
class ResearchReportGenerator:
    def summarize_quarter(self, period: Period, indicators: Mapping[str, float]) -> str:
        revenue = indicators.get("revenue", 0.0)
        net_income = indicators.get("net_income", 0.0)
        debt_ratio = indicators.get("debt_ratio", 0.0)
        r_and_d = indicators.get("r_and_d_intensity", 0.0)
        return (
            f"{period.year}Q{period.quarter}经营总结：收入{revenue:.2f}，"
            f"净利润{net_income:.2f}，负债率{debt_ratio:.2%}，"
            f"研发强度{r_and_d:.2%}。"
        )

    def generate_rating(self, indicators: Mapping[str, float]) -> Rating:
        growth = indicators.get("net_income_growth", 0.0)
        debt_ratio = indicators.get("debt_ratio", 0.0)
        if growth >= 0.2 and debt_ratio < 0.6:
            return Rating.BUY
        if growth >= 0.05 and debt_ratio < 0.7:
            return Rating.OVERWEIGHT
        if debt_ratio >= 0.85:
            return Rating.UNDERWEIGHT
        return Rating.NEUTRAL

    def forecast_next_quarter(self, indicators: Mapping[str, float]) -> str:
        revenue_growth = indicators.get("revenue_growth", 0.0)
        expense_growth = indicators.get("expense_growth", 0.0)
        if revenue_growth >= expense_growth:
            return "预计下一季度盈利能力保持或改善。"
        return "预计下一季度利润承压，需关注成本控制。"

    def compose_report(self, period: Period, indicators: Mapping[str, float]) -> Report:
        summary = self.summarize_quarter(period, indicators)
        rating = self.generate_rating(indicators)
        forecast = self.forecast_next_quarter(indicators)
        risks = "主要风险：收入波动、负债压力、研发投入不足。"
        report_id = f"report_{period.year}Q{period.quarter}"
        return Report(
            report_id=report_id,
            period=period,
            rating=rating,
            summary=summary,
            forecast=forecast,
            risks=risks,
        )
