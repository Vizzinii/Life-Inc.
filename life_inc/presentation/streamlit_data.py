import csv
from datetime import date, datetime
from decimal import Decimal
from io import StringIO
from typing import Iterable, List, Mapping, Optional, Tuple

from life_inc.accounting import Ledger
from life_inc.compliance import ComplianceEngine
from life_inc.core import AlertSeverity, Period, Rule, Signal
from life_inc.ingest import default_mapping_rules, map_to_chart_of_accounts, normalize_columns
from life_inc.market import PriceEngine
from life_inc.research import ResearchReportGenerator
from life_inc.statements import build_statement_bundle


def parse_csv_content(content: str) -> List[Mapping[str, str]]:
    reader = csv.DictReader(StringIO(content))
    return [dict(row) for row in reader]


def sample_records() -> List[Mapping[str, str]]:
    return [
        {"日期": "2026-01-05", "金额": "12000", "类别": "工资", "对方": "公司", "币种": "CNY"},
        {"日期": "2026-01-10", "金额": "1200", "类别": "餐饮", "对方": "餐厅", "币种": "CNY"},
        {"日期": "2026-01-15", "金额": "800", "类别": "交通", "对方": "出行", "币种": "CNY"},
        {"日期": "2026-01-20", "金额": "1500", "类别": "学习", "对方": "课程", "币种": "CNY"},
        {"日期": "2026-01-28", "金额": "2000", "类别": "房租", "对方": "房东", "币种": "CNY"},
    ]


def build_period(year: int, quarter: int, start_date: date, end_date: date) -> Period:
    return Period(start_date=start_date, end_date=end_date, quarter=quarter, year=year)


def build_data(records: Iterable[Mapping[str, str]], period: Period) -> Mapping[str, object]:
    normalized = normalize_columns(records)
    transactions = map_to_chart_of_accounts(normalized, default_mapping_rules())

    ledger = Ledger()
    ledger.post_transactions(transactions)
    trial_balance = ledger.generate_trial_balance(period)
    statements = build_statement_bundle(period, trial_balance)

    indicators = _build_indicators(statements)
    alerts = _evaluate_compliance(indicators)
    report = ResearchReportGenerator().compose_report(period, indicators)

    signals = _build_signals(transactions)
    engine = PriceEngine()
    ohlc = engine.generate_ohlc(signals)
    close_prices = [row["close"] for row in ohlc] if ohlc else []
    ma5 = engine.calc_ma(close_prices, 5)
    ma10 = engine.calc_ma(close_prices, 10)
    macd_pack = engine.calc_macd(close_prices)
    volume_by_date = _build_volume_by_date(transactions)

    return {
        "transactions": transactions,
        "statements": statements,
        "indicators": indicators,
        "alerts": alerts,
        "report": report,
        "ohlc": ohlc,
        "close_prices": close_prices,
        "ma5": ma5,
        "ma10": ma10,
        "macd": macd_pack.get("macd", []),
        "macd_signal": macd_pack.get("signal", []),
        "macd_hist": macd_pack.get("histogram", []),
        "volume_by_date": volume_by_date,
    }


def translate_key(key: str) -> str:
    mapping = {
        "assets_total": "资产总计(assets_total)",
        "liabilities_total": "负债总计(liabilities_total)",
        "equity_total": "权益总计(equity_total)",
        "net_assets": "净资产(net_assets)",
        "revenue_total": "收入合计(revenue_total)",
        "cost_total": "成本合计(cost_total)",
        "expense_total": "费用合计(expense_total)",
        "gross_profit": "毛利(gross_profit)",
        "net_income": "净利润(net_income)",
        "operating_total": "经营现金流(operating_total)",
        "investing_total": "投资现金流(investing_total)",
        "financing_total": "筹资现金流(financing_total)",
        "net_cash_flow": "净现金流(net_cash_flow)",
        "operating_cash": "经营现金净额(operating_cash)",
        "open": "开盘价(open)",
        "high": "最高价(high)",
        "low": "最低价(low)",
        "close": "收盘价(close)",
        "volume": "成交量(volume)",
        "date": "日期(date)",
        "period": "周期(period)",
        "id": "流水号(id)",
        "amount": "金额(amount)",
        "currency": "币种(currency)",
        "counterparty": "对方(counterparty)",
        "category": "类别(category)",
        "account": "科目(account)",
        "source": "来源(source)",
        "memo": "备注(memo)",
        "revenue": "收入(revenue)",
        "net_income_growth": "净利润增长(net_income_growth)",
        "revenue_growth": "收入增长(revenue_growth)",
        "expense_growth": "费用增长(expense_growth)",
        "debt_ratio": "负债率(debt_ratio)",
        "r_and_d_intensity": "研发强度(r_and_d_intensity)",
        "assets": "资产(assets)",
        "debt": "负债(debt)",
        "equity": "权益(equity)",
        "cash": "现金(cash)",
        "monthly_burn": "月度消耗(monthly_burn)",
        "r_and_d": "研发费用(r_and_d)",
    }
    if key in mapping:
        return mapping[key]
    if key.startswith("asset_"):
        return f"资产-{key[6:]}(asset_{key[6:]})"
    if key.startswith("liability_"):
        return f"负债-{key[10:]}(liability_{key[10:]})"
    if key.startswith("equity_"):
        return f"权益-{key[7:]}(equity_{key[7:]})"
    if key.startswith("revenue_"):
        return f"收入-{key[8:]}(revenue_{key[8:]})"
    if key.startswith("cost_"):
        return f"成本-{key[5:]}(cost_{key[5:]})"
    if key.startswith("expense_"):
        return f"费用-{key[8:]}(expense_{key[8:]})"
    return f"{key}({key})"


def format_statement(statement: Mapping[str, float]) -> List[Mapping[str, object]]:
    return [{"指标": translate_key(key), "数值": value} for key, value in statement.items()]


def format_transactions(transactions: Iterable[object]) -> List[Mapping[str, object]]:
    rows: List[Mapping[str, object]] = []
    for transaction in transactions:
        rows.append(
            {
                translate_key("id"): transaction.id,
                translate_key("date"): transaction.date.isoformat(),
                translate_key("amount"): float(transaction.amount),
                translate_key("currency"): transaction.currency,
                translate_key("counterparty"): transaction.counterparty,
                translate_key("category"): transaction.category,
                translate_key("account"): transaction.account,
                translate_key("source"): transaction.source,
                translate_key("memo"): transaction.memo or "",
            }
        )
    return rows


def format_ohlc(rows: Iterable[Mapping[str, float]]) -> List[Mapping[str, object]]:
    formatted: List[Mapping[str, object]] = []
    for row in rows:
        formatted.append({translate_key(key): value for key, value in row.items()})
    return formatted


def default_rules() -> List[Rule]:
    return [
        Rule(
            rule_id="debt_ratio",
            name="有息负债占净资产超70%",
            condition="debt_ratio:gt",
            threshold=Decimal("0.7"),
            severity=AlertSeverity.WARNING,
            action="*ST",
        ),
        Rule(
            rule_id="r_and_d",
            name="研发投入占营收低于3%",
            condition="r_and_d_intensity:lt",
            threshold=Decimal("0.03"),
            severity=AlertSeverity.WARNING,
            action="core_risk",
        ),
    ]


def _build_indicators(statements: Mapping[str, Mapping[str, float]]) -> Mapping[str, float]:
    income = statements.get("income_statement", {})
    balance = statements.get("balance_sheet", {})
    expense_total = income.get("expense_total", 0.0)
    return {
        "revenue": income.get("revenue_total", 0.0),
        "net_income": income.get("net_income", 0.0),
        "debt_ratio": 0.0,
        "r_and_d_intensity": 0.0,
        "revenue_growth": 0.0,
        "expense_growth": 0.0,
        "net_income_growth": 0.0,
        "assets": balance.get("assets_total", 0.0),
        "debt": balance.get("liabilities_total", 0.0),
        "equity": balance.get("equity_total", 0.0),
        "cash": balance.get("asset_cash", 0.0),
        "monthly_burn": abs(expense_total) / 3 if expense_total else 0.0,
        "r_and_d": 0.0,
    }


def _evaluate_compliance(indicators: Mapping[str, float]) -> List[Mapping[str, str]]:
    engine = ComplianceEngine(ruleset=default_rules())
    return engine.evaluate_rules(indicators)


def _build_signals(transactions: Iterable[object]) -> List[Signal]:
    signals: List[Signal] = []
    for index, transaction in enumerate(transactions, start=1):
        score = Decimal("0.5") + Decimal(index % 5) / Decimal("20")
        signals.append(
            Signal(
                signal_id=f"sig_{index}",
                date=transaction.date,
                mood_score=score,
                health_score=score,
                event_impact=score,
            )
        )
    return signals


def _build_volume_by_date(transactions: Iterable[object]) -> Mapping[str, float]:
    volumes: dict[str, float] = {}
    for transaction in transactions:
        key = transaction.date.isoformat()
        volumes[key] = volumes.get(key, 0.0) + float(abs(transaction.amount))
    return volumes


def aggregate_ohlc(
    ohlc_rows: Iterable[Mapping[str, float]],
    volume_by_date: Mapping[str, float],
    mode: str,
) -> List[Mapping[str, float]]:
    grouped: dict[str, List[Mapping[str, float]]] = {}
    volume_group: dict[str, float] = {}
    for row in ohlc_rows:
        date_key = row.get("date")
        if not date_key:
            continue
        group_key = _bucket_key(date_key, mode)
        grouped.setdefault(group_key, []).append(row)
        volume_group[group_key] = volume_group.get(group_key, 0.0) + float(
            volume_by_date.get(date_key, 0.0)
        )
    aggregated: List[Mapping[str, float]] = []
    for group_key in sorted(grouped.keys()):
        rows = grouped[group_key]
        open_price = rows[0]["open"]
        close_price = rows[-1]["close"]
        high_price = max(row["high"] for row in rows)
        low_price = min(row["low"] for row in rows)
        aggregated.append(
            {
                "period": group_key,
                "open": open_price,
                "high": high_price,
                "low": low_price,
                "close": close_price,
                "volume": volume_group.get(group_key, 0.0),
            }
        )
    return aggregated


def _bucket_key(date_text: str, mode: str) -> str:
    try:
        current_date = datetime.fromisoformat(date_text).date()
    except ValueError:
        return date_text
    if mode == "weekly":
        year, week, _ = current_date.isocalendar()
        return f"{year}-W{week:02d}"
    if mode == "monthly":
        return f"{current_date.year}-{current_date.month:02d}"
    return current_date.isoformat()
