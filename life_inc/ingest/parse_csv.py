import csv
import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable, List, Mapping, Optional

from life_inc.core.models import Transaction


def import_csv(file_path: str) -> List[Mapping[str, str]]:
    resolved_path = resolve_path(file_path)
    with resolved_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return [dict(row) for row in reader]


def detect_source(headers: Iterable[str]) -> str:
    normalized = {header.strip().lower() for header in headers}
    for header in normalized:
        if "wechat" in header or "微信" in header:
            return "wechat"
        if "alipay" in header or "支付宝" in header:
            return "alipay"
        if "bank" in header or "银行卡" in header or "账户" in header:
            return "bank"
    return "generic"


def normalize_columns(records: Iterable[Mapping[str, str]]) -> List[Mapping[str, str]]:
    normalized_records: List[Mapping[str, str]] = []
    for record in records:
        mapped: dict[str, str] = {}
        for key, value in record.items():
            if key is None:
                continue
            clean_key = key.strip().lower()
            target_key = _normalize_key(clean_key)
            mapped[target_key] = value.strip() if isinstance(value, str) else str(value)
        normalized_records.append(mapped)
    return normalized_records


def map_to_chart_of_accounts(
    records: Iterable[Mapping[str, str]],
    mapping_rules: Mapping[str, str],
) -> List[Transaction]:
    transactions: List[Transaction] = []
    for index, record in enumerate(records, start=1):
        date_value = _parse_date(record.get("date")) or datetime.utcnow().date()
        amount_value = _parse_decimal(record.get("amount")) or Decimal("0")
        category = record.get("category", "").strip() or "misc"
        mapped_account = mapping_rules.get(category, record.get("account", "").strip())
        if not mapped_account:
            mapped_account = "expense_misc" if amount_value >= 0 else "revenue_misc"
        transactions.append(
            Transaction(
                id=record.get("id", "").strip() or f"txn_{index}_{uuid.uuid4().hex[:8]}",
                date=date_value,
                amount=amount_value,
                currency=record.get("currency", "").strip() or "CNY",
                counterparty=record.get("counterparty", "").strip() or "unknown",
                category=category,
                account=mapped_account,
                source=record.get("source", "").strip() or "import",
                memo=record.get("memo", "").strip() or None,
            )
        )
    return transactions


def validate_entries(records: Iterable[Mapping[str, str]]) -> List[str]:
    issues: List[str] = []
    required_fields = ["date", "amount", "currency", "counterparty", "category"]
    for index, record in enumerate(records, start=1):
        for field in required_fields:
            if not record.get(field):
                issues.append(f"row {index} missing {field}")
        if record.get("amount"):
            if _parse_decimal(record.get("amount")) is None:
                issues.append(f"row {index} invalid amount")
        if record.get("date"):
            if _parse_date(record.get("date")) is None:
                issues.append(f"row {index} invalid date")
    return issues


def default_mapping_rules() -> Mapping[str, str]:
    return {
        "工资": "revenue_salary",
        "薪资": "revenue_salary",
        "奖金": "revenue_bonus",
        "兼职": "revenue_side",
        "投资收益": "revenue_invest",
        "房租": "expense_housing",
        "房贷": "liability_mortgage",
        "水电": "expense_utilities",
        "餐饮": "expense_food",
        "交通": "expense_transport",
        "学习": "expense_learning",
        "健身": "expense_health",
        "保险": "expense_insurance",
        "旅游": "expense_travel",
        "购物": "expense_shopping",
        "存款": "asset_savings",
        "理财": "asset_investment",
    }


def resolve_path(file_path: str) -> Path:
    return Path(file_path).expanduser().resolve()


def _normalize_key(key: str) -> str:
    mapping = {
        "日期": "date",
        "交易日期": "date",
        "date": "date",
        "时间": "date",
        "金额": "amount",
        "amount": "amount",
        "收支金额": "amount",
        "currency": "currency",
        "币种": "currency",
        "对方": "counterparty",
        "交易对方": "counterparty",
        "counterparty": "counterparty",
        "类别": "category",
        "分类": "category",
        "category": "category",
        "科目": "account",
        "account": "account",
        "来源": "source",
        "source": "source",
        "备注": "memo",
        "memo": "memo",
        "id": "id",
        "流水号": "id",
        "订单号": "id",
    }
    return mapping.get(key, key)


def _parse_date(value: Optional[str]) -> Optional[datetime.date]:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y%m%d"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.strip()).date()
    except ValueError:
        return None


def _parse_decimal(value: Optional[str]) -> Optional[Decimal]:
    if value is None:
        return None
    cleaned = value.replace(",", "").strip()
    if not cleaned:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None
