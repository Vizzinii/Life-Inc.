from typing import Dict, Mapping

from life_inc.core.models import Period


def build_balance_sheet(period: Period, trial_balance: Mapping[str, float]) -> Dict[str, float]:
    assets = _sum_prefix(trial_balance, "asset_")
    liabilities = _sum_prefix(trial_balance, "liability_")
    equity = _sum_prefix(trial_balance, "equity_")
    statement = {
        "assets_total": assets,
        "liabilities_total": liabilities,
        "equity_total": equity,
        "net_assets": assets - liabilities,
    }
    statement.update({key: value for key, value in trial_balance.items() if key.startswith("asset_")})
    statement.update(
        {key: value for key, value in trial_balance.items() if key.startswith("liability_")}
    )
    statement.update({key: value for key, value in trial_balance.items() if key.startswith("equity_")})
    return statement


def build_income_statement(period: Period, trial_balance: Mapping[str, float]) -> Dict[str, float]:
    revenue = _sum_prefix(trial_balance, "revenue_")
    cost = _sum_prefix(trial_balance, "cost_")
    expense = _sum_prefix(trial_balance, "expense_")
    gross_profit = revenue - cost
    net_income = gross_profit - expense
    statement = {
        "revenue_total": revenue,
        "cost_total": cost,
        "expense_total": expense,
        "gross_profit": gross_profit,
        "net_income": net_income,
    }
    statement.update({key: value for key, value in trial_balance.items() if key.startswith("revenue_")})
    statement.update({key: value for key, value in trial_balance.items() if key.startswith("cost_")})
    statement.update({key: value for key, value in trial_balance.items() if key.startswith("expense_")})
    return statement


def build_cash_flow(period: Period, cash_movements: Mapping[str, float]) -> Dict[str, float]:
    operating = _sum_prefix(cash_movements, "operating_")
    investing = _sum_prefix(cash_movements, "investing_")
    financing = _sum_prefix(cash_movements, "financing_")
    total = operating + investing + financing
    statement = {
        "operating_total": operating,
        "investing_total": investing,
        "financing_total": financing,
        "net_cash_flow": total,
    }
    statement.update(cash_movements)
    return statement


def format_disclosure(statement: Mapping[str, float]) -> str:
    lines = [f"{key}: {value:.2f}" for key, value in sorted(statement.items())]
    return "\n".join(lines)


def build_statement_bundle(
    period: Period,
    trial_balance: Mapping[str, float],
    cash_account: str = "asset_cash",
) -> Dict[str, Mapping[str, float]]:
    balance_sheet = build_balance_sheet(period, trial_balance)
    income_statement = build_income_statement(period, trial_balance)
    cash_movements = {"operating_cash": trial_balance.get(cash_account, 0.0)}
    cash_flow = build_cash_flow(period, cash_movements)
    return {
        "balance_sheet": balance_sheet,
        "income_statement": income_statement,
        "cash_flow": cash_flow,
    }


def _sum_prefix(records: Mapping[str, float], prefix: str) -> float:
    return sum(value for key, value in records.items() if key.startswith(prefix))
