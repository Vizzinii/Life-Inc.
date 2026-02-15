import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, Iterable, List, Mapping

from life_inc.core.models import JournalEntry, Period, Transaction


@dataclass
class Ledger:
    journal_entries: List[JournalEntry] = field(default_factory=list)

    def post_journal(self, entry: JournalEntry) -> None:
        self.journal_entries.append(entry)

    def post_transactions(self, transactions: Iterable[Transaction], cash_account: str = "asset_cash") -> None:
        for transaction in transactions:
            amount = abs(transaction.amount)
            debit_account, credit_account = _resolve_accounts(transaction, cash_account)
            self.post_journal(
                JournalEntry(
                    entry_id=f"je_{uuid.uuid4().hex[:8]}",
                    date=transaction.date,
                    debit_account=debit_account,
                    credit_account=credit_account,
                    amount=amount,
                    memo=transaction.memo,
                )
            )

    def aggregate_by_period(self, period: Period) -> List[JournalEntry]:
        return [
            entry
            for entry in self.journal_entries
            if period.start_date <= entry.date <= period.end_date
        ]

    def generate_trial_balance(self, period: Period) -> Dict[str, float]:
        balances: Dict[str, float] = {}
        for entry in self.aggregate_by_period(period):
            balances[entry.debit_account] = balances.get(entry.debit_account, 0.0) + float(
                entry.amount
            )
            balances[entry.credit_account] = balances.get(entry.credit_account, 0.0) - float(
                entry.amount
            )
        return balances

    def close_period(self, period: Period) -> Mapping[str, float]:
        return self.generate_trial_balance(period)


def _resolve_accounts(transaction: Transaction, cash_account: str) -> tuple[str, str]:
    account = transaction.account or "expense_misc"
    if account.startswith("revenue_"):
        return cash_account, account
    if account.startswith(("expense_", "cost_", "asset_", "liability_")):
        return account, cash_account
    if transaction.amount < 0:
        return cash_account, "revenue_misc"
    return "expense_misc", cash_account
