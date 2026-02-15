from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

from life_inc.core.models import Period


@dataclass
class ReportPortal:
    def render_annual_report(self, period: Period, statements: Mapping[str, Mapping[str, float]]) -> str:
        lines = [f"{period.year}年度报告"]
        for name, statement in statements.items():
            lines.append(f"[{name}]")
            for key, value in statement.items():
                lines.append(f"{key}: {value:.2f}")
        return "\n".join(lines)

    def render_alerts(self, alerts: Mapping[str, str]) -> str:
        lines = ["监管提示"]
        for key, value in alerts.items():
            lines.append(f"{key}: {value}")
        return "\n".join(lines)

    def render_dashboard(
        self,
        period: Period,
        statements: Mapping[str, Mapping[str, float]],
        alerts: Sequence[Mapping[str, str]],
    ) -> str:
        html_sections = [
            "<html><head><meta charset='utf-8'><title>人生上市有限公司</title></head><body>",
            f"<h1>{period.year}Q{period.quarter} 经营看板</h1>",
        ]
        for name, statement in statements.items():
            html_sections.append(f"<h2>{name}</h2>")
            html_sections.append(_table_from_mapping(statement))
        if alerts:
            html_sections.append("<h2>监管提示</h2>")
            html_sections.append(_table_from_rows(alerts))
        html_sections.append("</body></html>")
        return "\n".join(html_sections)

    def export_pdf(self, report: str, output_path: str) -> str:
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(report)
        return output_path

    def export_html(self, html: str, output_path: str) -> str:
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(html)
        return output_path


def _table_from_mapping(statement: Mapping[str, float]) -> str:
    rows = [
        "<table border='1' cellspacing='0' cellpadding='6'>",
        "<tr><th>科目</th><th>金额</th></tr>",
    ]
    for key, value in statement.items():
        rows.append(f"<tr><td>{key}</td><td>{value:.2f}</td></tr>")
    rows.append("</table>")
    return "\n".join(rows)


def _table_from_rows(rows_data: Iterable[Mapping[str, str]]) -> str:
    rows_data = list(rows_data)
    if not rows_data:
        return ""
    headers = list(rows_data[0].keys())
    rows = [
        "<table border='1' cellspacing='0' cellpadding='6'>",
        "<tr>" + "".join(f"<th>{header}</th>" for header in headers) + "</tr>",
    ]
    for row in rows_data:
        rows.append("<tr>" + "".join(f"<td>{row.get(header, '')}</td>" for header in headers) + "</tr>")
    rows.append("</table>")
    return "\n".join(rows)
