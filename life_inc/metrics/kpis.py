from typing import Mapping


def calc_roe(indicators: Mapping[str, float]) -> float:
    net_income = indicators.get("net_income", 0.0)
    equity = indicators.get("equity", 0.0)
    if equity == 0:
        return 0.0
    return net_income / equity


def calc_debt_ratio(indicators: Mapping[str, float]) -> float:
    debt = indicators.get("debt", 0.0)
    assets = indicators.get("assets", 0.0)
    if assets == 0:
        return 0.0
    return debt / assets


def calc_r_and_d_intensity(indicators: Mapping[str, float]) -> float:
    r_and_d = indicators.get("r_and_d", 0.0)
    revenue = indicators.get("revenue", 0.0)
    if revenue == 0:
        return 0.0
    return r_and_d / revenue


def calc_runway(indicators: Mapping[str, float]) -> float:
    cash = indicators.get("cash", 0.0)
    monthly_burn = indicators.get("monthly_burn", 0.0)
    if monthly_burn == 0:
        return 0.0
    return cash / monthly_burn
