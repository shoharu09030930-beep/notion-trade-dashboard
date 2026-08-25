import pandas as pd
import streamlit as st

from ui.theme import render_metric_card


def safe_float(value, default=0.0):
    try:
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def format_money(value):
    amount = safe_float(value)
    sign = "-" if amount < 0 else ""
    return f"{sign}¥{abs(amount):,.0f}"


def format_ratio(value):
    if pd.isna(value):
        return "-"
    return f"{safe_float(value):.2f}"


def format_percent(value):
    return f"{safe_float(value):.1f}%"


def average_pl(filtered_df):
    if "損益" not in filtered_df.columns:
        return 0
    valid_df = filtered_df[filtered_df["損益"] != 0]
    if valid_df.empty:
        return 0
    return valid_df["損益"].mean()


def render_metric_grid(metrics, filtered_df):
    total_pl = safe_float(metrics.get("総損益"))
    max_dd = safe_float(metrics.get("最大DD金額"))
    avg_pl = average_pl(filtered_df)

    cards = [
        {
            "label": "勝率",
            "value": format_percent(metrics.get("勝率")),
            "note": "引き分け除外",
            "tone": "green" if safe_float(metrics.get("勝率")) >= 50 else "amber",
        },
        {
            "label": "リスクリワード",
            "value": format_ratio(metrics.get("RR")),
            "note": "平均利益 / 平均損失",
            "tone": "cyan",
        },
        {
            "label": "最大ドローダウン",
            "value": format_money(max_dd),
            "note": "累積損益ベース",
            "tone": "red" if max_dd < 0 else "cyan",
        },
        {
            "label": "総損益",
            "value": format_money(total_pl),
            "note": "フィルタ後",
            "tone": "green" if total_pl >= 0 else "red",
        },
        {
            "label": "トレード回数",
            "value": f"{metrics.get('トレード数', 0):,}",
            "note": f"全{metrics.get('全検証数', len(filtered_df)):,}件",
            "tone": "cyan",
        },
        {
            "label": "平均保有時間",
            "value": str(metrics.get("平均保有時間", "N/A")),
            "note": "0分を除外",
            "tone": "amber",
        },
        {
            "label": "プロフィットファクター",
            "value": format_ratio(metrics.get("PF")),
            "note": "総利益 / 総損失",
            "tone": "green" if safe_float(metrics.get("PF")) >= 1 else "red",
        },
        {
            "label": "平均損益",
            "value": format_money(avg_pl),
            "note": "損益0を除外",
            "tone": "green" if avg_pl >= 0 else "red",
        },
    ]

    for row_start in range(0, len(cards), 4):
        cols = st.columns(4, gap="small")
        for col, card in zip(cols, cards[row_start : row_start + 4]):
            with col:
                render_metric_card(
                    card["label"],
                    card["value"],
                    card["note"],
                    card["tone"],
                )


def render_downloads(filtered_df, metrics, ratio_formatter):
    csv = filtered_df.to_csv(index=False).encode("utf-8_sig")

    report_text = f"""
Analysis Report
================
Win Rate: {format_percent(metrics.get('勝率'))}
PF: {ratio_formatter(metrics.get('PF'))}
RR: {ratio_formatter(metrics.get('RR'))}
Total P/L: {metrics.get('総損益')}
Max DD: {metrics.get('最大DD金額')}
Trades: {metrics.get('トレード数')}
"""

    left, right = st.columns(2)
    left.download_button(
        label="CSVダウンロード",
        data=csv,
        file_name="filtered_trade_data.csv",
        mime="text/csv",
        use_container_width=True,
    )
    right.download_button(
        label="レポートダウンロード",
        data=report_text,
        file_name="analysis_report.txt",
        mime="text/plain",
        use_container_width=True,
    )
