import json
from datetime import date
from pathlib import Path

import streamlit as st

from life_inc.presentation.streamlit_data import build_data, build_period, parse_csv_content, sample_records, translate_key


def main() -> None:
    st.set_page_config(page_title="自定义指标", layout="wide")
    st.title("自定义指标配置")

    records, period = _load_inputs()
    records = _merge_manual_records(records)
    data = build_data(records, period)
    indicators = data["indicators"]

    st.subheader("使用指南")
    st.markdown("选择指标并设置权重，可保存为模板，下次直接复用。")

    configs = _load_configs()
    config_names = ["(未选择)"] + sorted(configs.keys())
    selected_config = st.selectbox("已保存配置", options=config_names, index=0)

    if "selected_indicators" not in st.session_state:
        st.session_state.selected_indicators = ["revenue", "net_income"]
    if "weights" not in st.session_state:
        st.session_state.weights = {key: 0.2 for key in st.session_state.selected_indicators}

    if selected_config != "(未选择)":
        preset = configs.get(selected_config, {})
        st.session_state.selected_indicators = list(preset.keys())
        st.session_state.weights = preset

    st.subheader("指标权重配置")
    options = list(indicators.keys())
    selected = st.multiselect(
        "选择指标",
        options,
        default=st.session_state.selected_indicators,
        key="selected_indicator_picker",
    )

    weights = {}
    for key in selected:
        default_value = st.session_state.weights.get(key, 0.2)
        weights[key] = st.slider(
            f"{key} 权重", min_value=0.0, max_value=1.0, value=default_value, key=f"weight_{key}"
        )

    st.session_state.selected_indicators = selected
    st.session_state.weights = weights

    st.subheader("保存与复用")
    config_name = st.text_input("配置名称")
    if st.button("保存配置"):
        if config_name.strip():
            configs[config_name.strip()] = weights
            _save_configs(configs)
            st.success("已保存，可在下拉框中复用。")
    export_name = st.text_input("导出文件名", value="indicator_templates.json")
    st.download_button(
        "导出模板(JSON)",
        data=json.dumps(configs, ensure_ascii=False, indent=2),
        file_name=export_name,
        mime="application/json",
    )
    imported = st.file_uploader("导入模板(JSON)", type=["json"])
    if imported is not None:
        imported_data = _load_json_from_bytes(imported.getvalue())
        if imported_data:
            configs.update(imported_data)
            _save_configs(configs)
            st.success("已导入模板，可在下拉框中复用。")

    composite = _calculate_composite(indicators, weights)
    st.metric("综合评分", f"{composite:.4f}")

    st.subheader("指标明细")
    st.table(
        [
            {"指标": translate_key(key), "数值": indicators.get(key, 0.0), "权重": weights.get(key, 0.0)}
            for key in selected
        ]
    )


def _calculate_composite(indicators, weights):
    total_weight = sum(weights.values())
    if total_weight == 0:
        return 0.0
    return sum(indicators.get(key, 0.0) * weight for key, weight in weights.items()) / total_weight


def _load_inputs():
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

    period = build_period(year, quarter, start_date, end_date)
    return records, period


def _config_path() -> Path:
    return Path("custom_indicator_configs.json")


def _load_configs():
    path = _config_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _save_configs(configs):
    path = _config_path()
    path.write_text(json.dumps(configs, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_json_from_bytes(data: bytes):
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}


def _merge_manual_records(records):
    manual = st.session_state.get("manual_records", [])
    return list(records) + manual


def _render_manual_entry():
    st.session_state.setdefault("manual_records", [])
    with st.expander("手动新增流水"):
        tab_add, tab_edit, tab_import = st.tabs(["新增", "编辑/删除", "批量导入"])
        with tab_add:
            with st.form("manual_entry_custom_add"):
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
                with st.form("manual_entry_custom_edit"):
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


main()
