from dataclasses import dataclass, field
from typing import List, Mapping

from life_inc.core.models import AlertSeverity, Rule


@dataclass
class ComplianceEngine:
    ruleset: List[Rule] = field(default_factory=list)
    alert_history: List[Mapping[str, str]] = field(default_factory=list)
    current_alerts: List[Mapping[str, str]] = field(default_factory=list)

    def evaluate_rules(self, indicators: Mapping[str, float]) -> List[Mapping[str, str]]:
        self.current_alerts = []
        for rule in self.ruleset:
            metric_key, operator = _parse_condition(rule.condition)
            value = indicators.get(metric_key)
            if value is None:
                continue
            if _compare_value(value, float(rule.threshold), operator):
                message = f"{rule.name} threshold breached"
                self.trigger_alert(rule, message)
        return self.current_alerts

    def trigger_alert(self, rule: Rule, message: str) -> None:
        record = {
            "rule_id": rule.rule_id,
            "name": rule.name,
            "severity": rule.severity.value,
            "message": message,
            "action": rule.action,
        }
        self.current_alerts.append(record)
        self.alert_history.append(record)

    def schedule_recheck(self, rule: Rule) -> None:
        self.alert_history.append(
            {
                "rule_id": rule.rule_id,
                "name": rule.name,
                "severity": rule.severity.value,
                "message": "scheduled recheck",
                "action": rule.action,
            }
        )

    def severity_score(self, severity: AlertSeverity) -> int:
        scores = {
            AlertSeverity.INFO: 1,
            AlertSeverity.WARNING: 5,
            AlertSeverity.CRITICAL: 9,
        }
        return scores.get(severity, 0)


def _parse_condition(condition: str) -> tuple[str, str]:
    if ":" in condition:
        metric_key, operator = condition.split(":", 1)
        return metric_key.strip(), operator.strip()
    return condition.strip(), "gt"


def _compare_value(value: float, threshold: float, operator: str) -> bool:
    if operator == "lt":
        return value < threshold
    if operator == "lte":
        return value <= threshold
    if operator == "gt":
        return value > threshold
    if operator == "gte":
        return value >= threshold
    if operator == "eq":
        return value == threshold
    if operator == "neq":
        return value != threshold
    return False
