from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional


class AccountType(str, Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    COST = "cost"
    EXPENSE = "expense"


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Rating(str, Enum):
    BUY = "buy"
    OVERWEIGHT = "overweight"
    NEUTRAL = "neutral"
    UNDERWEIGHT = "underweight"


@dataclass(frozen=True)
class Transaction:
    id: str
    date: date
    amount: Decimal
    currency: str
    counterparty: str
    category: str
    account: str
    source: str
    memo: Optional[str] = None


@dataclass(frozen=True)
class Account:
    code: str
    name: str
    type: AccountType
    parent_code: Optional[str] = None


@dataclass(frozen=True)
class JournalEntry:
    entry_id: str
    date: date
    debit_account: str
    credit_account: str
    amount: Decimal
    memo: Optional[str] = None


@dataclass(frozen=True)
class Period:
    start_date: date
    end_date: date
    quarter: int
    year: int


@dataclass(frozen=True)
class Rule:
    rule_id: str
    name: str
    condition: str
    threshold: Decimal
    severity: AlertSeverity
    action: str


@dataclass(frozen=True)
class Report:
    report_id: str
    period: Period
    rating: Rating
    summary: str
    forecast: str
    risks: str


@dataclass(frozen=True)
class Signal:
    signal_id: str
    date: date
    mood_score: Decimal
    health_score: Decimal
    event_impact: Decimal
