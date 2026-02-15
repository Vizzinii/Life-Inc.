from dataclasses import dataclass, field
from typing import Iterable, List, Mapping

from life_inc.core.models import Signal


@dataclass
class PriceEngine:
    daily_signals: List[Signal] = field(default_factory=list)

    def compute_close_price(self, signals: Iterable[Signal]) -> float:
        scores = [_signal_score(signal) for signal in signals]
        if not scores:
            return 0.0
        return sum(scores) / len(scores)

    def generate_ohlc(self, signals: Iterable[Signal]) -> List[Mapping[str, float]]:
        grouped: dict[str, List[Signal]] = {}
        for signal in signals:
            key = signal.date.isoformat()
            grouped.setdefault(key, []).append(signal)
        rows: List[Mapping[str, float]] = []
        previous_close = 0.0
        for key in sorted(grouped.keys()):
            daily_scores = [_signal_score(signal) for signal in grouped[key]]
            close_price = sum(daily_scores) / len(daily_scores)
            open_price = previous_close if rows else close_price
            rows.append(
                {
                    "date": key,
                    "open": open_price,
                    "high": max(daily_scores),
                    "low": min(daily_scores),
                    "close": close_price,
                }
            )
            previous_close = close_price
        return rows

    def calc_ma(self, prices: Iterable[float], window: int) -> List[float]:
        price_list = list(prices)
        if window <= 0:
            return []
        averages: List[float] = []
        for index in range(len(price_list)):
            start = max(0, index - window + 1)
            segment = price_list[start : index + 1]
            averages.append(sum(segment) / len(segment))
        return averages

    def calc_macd(self, prices: Iterable[float]) -> Mapping[str, List[float]]:
        price_list = list(prices)
        if not price_list:
            return {"macd": [], "signal": [], "histogram": []}
        ema_fast = _ema(price_list, 12)
        ema_slow = _ema(price_list, 26)
        macd = [fast - slow for fast, slow in zip(ema_fast, ema_slow)]
        signal = _ema(macd, 9)
        histogram = [m - s for m, s in zip(macd, signal)]
        return {"macd": macd, "signal": signal, "histogram": histogram}

    def simulate_trade(self, orders: Iterable[Mapping[str, float]]) -> Mapping[str, float]:
        position = 0.0
        cash_flow = 0.0
        for order in orders:
            side = str(order.get("side", "buy")).lower()
            price = float(order.get("price", 0.0))
            quantity = float(order.get("quantity", 0.0))
            if side == "sell":
                position -= quantity
                cash_flow += price * quantity
            else:
                position += quantity
                cash_flow -= price * quantity
        return {"position": position, "cash_flow": cash_flow}


def _signal_score(signal: Signal) -> float:
    score = signal.mood_score + signal.health_score + signal.event_impact
    return float(score / 3)


def _ema(values: List[float], window: int) -> List[float]:
    if not values:
        return []
    multiplier = 2 / (window + 1)
    ema_values = [values[0]]
    for value in values[1:]:
        ema_values.append((value - ema_values[-1]) * multiplier + ema_values[-1])
    return ema_values
