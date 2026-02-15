import json
from datetime import date

import streamlit as st

from life_inc.presentation.streamlit_data import (
    build_data,
    build_period,
    parse_csv_content,
    sample_records,
)


def main() -> None:
    st.set_page_config(page_title="人生上市有限公司", layout="wide")
    st.title("人生上市有限公司")

    st.subheader("使用指南")
    st.markdown(
        "1. 上传 CSV 或直接使用样例数据。\n"
        "2. 选择时间范围。\n"
        "3. 在左侧导航栏切换页面查看三大表、趋势与自定义指标。"
    )

    with st.sidebar:
        uploaded_file = st.file_uploader("导入账单 CSV", type=["csv"])
        year = st.number_input("年份", value=2026, step=1)
        quarter = st.selectbox("季度", options=[1, 2, 3, 4], index=0)
        start_date = st.date_input("开始日期", value=date(2026, 1, 1))
        end_date = st.date_input("结束日期", value=date(2026, 3, 31))
        _render_manual_entry()

    records = sample_records()
    if uploaded_file is not None:
        content = uploaded_file.getvalue().decode("utf-8-sig")
        records = parse_csv_content(content)
    records = _merge_manual_records(records)

    period = build_period(year, quarter, start_date, end_date)
    data = build_data(records, period)

    st.subheader("经营概览")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("营业收入(revenue)", f"{data['indicators'].get('revenue', 0.0):.2f}")
    col2.metric("净利润(net_income)", f"{data['indicators'].get('net_income', 0.0):.2f}")
    col3.metric("负债率(debt_ratio)", f"{data['indicators'].get('debt_ratio', 0.0):.2%}")
    col4.metric("研发强度(r_and_d_intensity)", f"{data['indicators'].get('r_and_d_intensity', 0.0):.2%}")
    if data["alerts"]:
        st.subheader("监管提示")
        st.table(data["alerts"])

    st.subheader("券商研报")
    st.write(f"评级：{data['report'].rating.value}")
    st.write(data["report"].summary)
    st.write(data["report"].forecast)
    st.write(data["report"].risks)


def _merge_manual_records(records):
    manual = st.session_state.get("manual_records", [])
    return list(records) + manual


def _render_manual_entry():
    st.session_state.setdefault("manual_records", [])
    with st.expander("手动新增流水"):
        tab_add, tab_edit, tab_import = st.tabs(["新增", "编辑/删除", "批量导入"])
        with tab_add:
            with st.form("manual_entry_add"):
                entry_date = st.date_input("日期(date)", value=date(2026, 1, 1))
                entry_type = st.selectbox("类型(type)", options=["支出(expense)", "收入(income)"], index=0)
                amount = st.number_input("金额(amount)", min_value=0.0, value=0.0, step=10.0)
                category = st.text_input("类别(category)", value="餐饮")
                counterparty = st.text_input("对方(counterparty)", value="对方")
                account = st.text_input("科目(account，可选)", value="")
                currency = st.text_input("币种(currency)", value="CNY")
                memo = st.text_input("备注(memo)", value="")
                submitted = st.form_submit_button("添加")
            if submitted:
                signed_amount = -amount if "收入" in entry_type else amount
                record = {
                    "日期": entry_date.isoformat(),
                    "金额": str(signed_amount),
                    "类别": category or "misc",
                    "对方": counterparty or "unknown",
                    "币种": currency or "CNY",
                    "备注": memo,
                    "科目": account,
                    "来源": "manual",
                }
                st.session_state.manual_records.append(record)
                st.success("已添加，刷新页面即可看到更新结果。")
        with tab_edit:
            if st.session_state.manual_records:
                options = [
                    f"{index + 1}. {record.get('日期', '')} / {record.get('类别', '')} / {record.get('金额', '')}"
                    for index, record in enumerate(st.session_state.manual_records)
                ]
                selected_index = st.selectbox(
                    "选择流水",
                    options=list(range(len(options))),
                    format_func=lambda idx: options[idx],
                )
                record = st.session_state.manual_records[selected_index]
                record_date = _safe_parse_date(record.get("日期"))
                record_amount = abs(float(record.get("金额", 0.0)))
                record_type = "收入(income)" if float(record.get("金额", 0.0)) < 0 else "支出(expense)"
                with st.form("manual_entry_edit"):
                    entry_date = st.date_input("日期(date)", value=record_date)
                    entry_type = st.selectbox("类型(type)", options=["支出(expense)", "收入(income)"], index=0 if record_type == "支出(expense)" else 1)
                    amount = st.number_input("金额(amount)", min_value=0.0, value=record_amount, step=10.0)
                    category = st.text_input("类别(category)", value=record.get("类别", ""))
                    counterparty = st.text_input("对方(counterparty)", value=record.get("对方", ""))
                    account = st.text_input("科目(account，可选)", value=record.get("科目", ""))
                    currency = st.text_input("币种(currency)", value=record.get("币种", "CNY"))
                    memo = st.text_input("备注(memo)", value=record.get("备注", ""))
                    updated = st.form_submit_button("保存修改")
                if updated:
                    signed_amount = -amount if "收入" in entry_type else amount
                    record.update(
                        {
                            "日期": entry_date.isoformat(),
                            "金额": str(signed_amount),
                            "类别": category or "misc",
                            "对方": counterparty or "unknown",
                            "币种": currency or "CNY",
                            "备注": memo,
                            "科目": account,
                            "来源": record.get("来源", "manual"),
                        }
                    )
                    st.success("已保存修改。")
                if st.button("删除选中流水"):
                    st.session_state.manual_records.pop(selected_index)
                    st.success("已删除。")
            else:
                st.info("暂无手动新增流水。")
        with tab_import:
            template_records = [
                {"日期": "2026-02-01", "金额": "1000", "类别": "交通", "对方": "地铁", "币种": "CNY", "备注": "示例", "科目": "expense_transport", "来源": "manual"},
                {"日期": "2026-02-02", "金额": "-5000", "类别": "兼职", "对方": "客户", "币种": "CNY", "备注": "示例", "科目": "revenue_service", "来源": "manual"},
            ]
            st.download_button(
                "下载导入模板(JSON)",
                data=json.dumps(template_records, ensure_ascii=False, indent=2),
                file_name="manual_records_template.json",
                mime="application/json",
            )
            imported = st.file_uploader("导入模板文件(JSON/CSV)", type=["json", "csv"])
            if imported is not None:
                imported_records = _parse_imported_records(imported.getvalue(), imported.name)
                if imported_records:
                    st.session_state.manual_records.extend(imported_records)
                    st.success(f"已导入 {len(imported_records)} 条流水。")
                else:
                    st.error("未识别到有效数据，请检查文件格式。")


def _safe_parse_date(value):
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return date(2026, 1, 1)
    return date(2026, 1, 1)


def _parse_imported_records(data: bytes, filename: str):
    if filename.lower().endswith(".csv"):
        content = data.decode("utf-8-sig")
        return parse_csv_content(content)
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return []
    if isinstance(payload, dict):
        records = payload.get("records", [])
        return records if isinstance(records, list) else []
    return payload if isinstance(payload, list) else []


if __name__ == "__main__":
    main()
