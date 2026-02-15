import json
from datetime import date

import streamlit as st

from life_inc.market import PriceEngine
from life_inc.presentation.streamlit_data import (
    aggregate_ohlc,
    build_data,
    build_period,
    format_ohlc,
    parse_csv_content,
    sample_records,
)


def main() -> None:
    st.set_page_config(page_title="趋势与K线", layout="wide")
    st.title("趋势与K线")

    records, period = _load_inputs()
    records = _merge_manual_records(records)
    data = build_data(records, period)

    st.subheader("使用指南")
    st.markdown("选择周期后即可查看K线、成交量与MACD走势，并支持多周期叠加对比。")

    period_mode = st.selectbox("选择周期", options=["日线", "周线", "月线"], index=0)
    mode_key = {"日线": "daily", "周线": "weekly", "月线": "monthly"}[period_mode]

    aggregated = aggregate_ohlc(data["ohlc"], data["volume_by_date"], mode_key)
    closes = [row["close"] for row in aggregated]
    volumes = [row["volume"] for row in aggregated]
    engine = PriceEngine()
    ma5 = engine.calc_ma(closes, 5)
    ma10 = engine.calc_ma(closes, 10)
    macd_pack = engine.calc_macd(closes)

    st.subheader("多周期K线叠加对比")
    compare_modes = st.multiselect("选择对比周期", options=["日线", "周线", "月线"], default=["日线", "周线"])
    compare_series = _build_compare_series(data, compare_modes)
    st.line_chart(compare_series)

    st.subheader("趋势与均线")
    st.line_chart(_build_chart_series(closes, ma5, ma10))

    st.subheader("交易量")
    st.bar_chart(_build_volume_series(volumes))

    st.subheader("MACD")
    st.line_chart(
        _build_macd_series(macd_pack.get("macd", []), macd_pack.get("signal", []))
    )
    st.bar_chart(_build_macd_histogram(macd_pack.get("histogram", [])))

    st.subheader("K线明细")
    st.table(format_ohlc(aggregated))


def _build_chart_series(close_prices, ma5, ma10):
    max_len = max(len(close_prices), len(ma5), len(ma10))
    return {
        "收盘价(close)": _pad_series(close_prices, max_len),
        "均线5(MA5)": _pad_series(ma5, max_len),
        "均线10(MA10)": _pad_series(ma10, max_len),
    }


def _pad_series(values, length):
    padded = list(values)
    if len(padded) < length:
        padded.extend([None] * (length - len(padded)))
    return padded


def _build_macd_series(macd, signal):
    max_len = max(len(macd), len(signal))
    return {
        "MACD(macd)": _pad_series(macd, max_len),
        "信号线(signal)": _pad_series(signal, max_len),
    }


def _build_macd_histogram(histogram):
    return {"柱状图(histogram)": histogram}


def _build_volume_series(volumes):
    return {"成交量(volume)": volumes}


def _build_compare_series(data, modes):
    series = {}
    label_map = {"日线": "daily", "周线": "weekly", "月线": "monthly"}
    for label in modes:
        mode_key = label_map[label]
        aggregated = aggregate_ohlc(data["ohlc"], data["volume_by_date"], mode_key)
        closes = [row["close"] for row in aggregated]
        series[f"{label}收盘价(close)"] = closes
    return series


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


def _merge_manual_records(records):
    manual = st.session_state.get("manual_records", [])
    return list(records) + manual


def _render_manual_entry():
    st.session_state.setdefault("manual_records", [])
    with st.expander("手动新增流水"):
        tab_add, tab_edit, tab_import = st.tabs(["新增", "编辑/删除", "批量导入"])
        with tab_add:
            with st.form("manual_entry_market_add"):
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
                with st.form("manual_entry_market_edit"):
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
