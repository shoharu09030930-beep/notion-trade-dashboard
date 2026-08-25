import streamlit as st

import analyzer
import notion_loader
import visualizer
from ui.dashboard import (
    format_money,
    format_ratio,
    render_downloads,
    render_metric_grid,
)
from ui.filters import (
    apply_selected_filters,
    build_active_filter_labels,
    clear_filter_state,
    prepare_filter_frame,
    render_filter_controls,
)
from ui.theme import (
    inject_global_styles,
    render_active_filter_bar,
    render_app_header,
    render_chart_shell,
    render_panel_heading,
)


st.set_page_config(
    page_title="FXトレード分析",
    page_icon="favicon.png",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={
        "Get Help": "https://streamlit.io",
        "Report a bug": "https://github.com/streamlit/streamlit/issues",
        "About": """
        # FXトレード分析アプリ
        Notionのトレード記録を可視化・分析するためのダッシュボードです。
        """,
    },
)

inject_global_styles()


def read_config():
    try:
        return {
            "token": st.secrets["NOTION_TOKEN"],
            "backtest_db": st.secrets["DATABASE_ID"],
            "real_db": st.secrets["DATABASE_ID_REAL"],
            "from_secrets": True,
        }
    except Exception:
        return {
            "token": "",
            "backtest_db": "",
            "real_db": "",
            "from_secrets": False,
        }


def rerun_app():
    if hasattr(st, "rerun"):
        st.rerun()
    else:
        st.experimental_rerun()


def render_connection_inputs(config):
    if config["from_secrets"]:
        return config

    st.warning(".streamlit/secrets.toml に Notion 設定が見つかりません。")
    config["token"] = st.text_input("Notion API Token", type="password")
    config["backtest_db"] = st.text_input("Database ID (過去検証)")
    config["real_db"] = st.text_input("Database ID (実トレード)")
    return config


def resolve_database_id(data_source, config):
    if data_source == "過去検証":
        return config["backtest_db"], "過去検証"
    return config["real_db"], "実トレード"


def render_empty_state(message):
    st.markdown(f'<div class="empty-state">{message}</div>', unsafe_allow_html=True)


config = read_config()

control_col, dashboard_col = st.columns([0.2, 0.8], gap="large")

with control_col:
    render_panel_heading("CONTROL", "データとフィルタ")

    data_source = st.radio(
        "データソース",
        ["過去検証", "実トレード"],
        index=0,
        horizontal=True,
    )

    config = render_connection_inputs(config)
    database_id, source_label = resolve_database_id(data_source, config)

    action_cols = st.columns([0.55, 0.45], gap="small")
    refresh_clicked = action_cols[0].button("データ更新", type="primary", use_container_width=True)
    clear_clicked = action_cols[1].button("フィルタ解除", use_container_width=True)

    if refresh_clicked:
        st.cache_data.clear()

    if clear_clicked:
        clear_filter_state()
        rerun_app()

    base_risk = st.number_input(
        "基準リスク額 (1R)",
        value=39000,
        min_value=0,
        step=1000,
    )

    if not config["token"] or not database_id:
        render_empty_state("Notion API Token と Database ID を入力してください。")
        st.stop()

    with st.spinner("Notionデータ取得中..."):
        raw_df = notion_loader.load_data(database_id, config["token"])

    if raw_df.empty:
        render_empty_state("データがありません。API設定またはトレード履歴を確認してください。")
        st.stop()

    df = prepare_filter_frame(raw_df)
    selected_filters, date_range = render_filter_controls(df)

filtered_df = apply_selected_filters(df, selected_filters, date_range)
active_filters = build_active_filter_labels(df, selected_filters, date_range)
metrics, analyzed_df = analyzer.calculate_metrics(filtered_df.copy())

with dashboard_col:
    render_app_header(
        title="FX Trade Analytics",
        source_label=source_label,
        total_count=len(df),
        filtered_count=len(filtered_df),
        base_risk=base_risk,
    )

    render_active_filter_bar(active_filters)

    if filtered_df.empty:
        render_empty_state("条件に一致するトレードがありません。")
        st.stop()

    render_metric_grid(metrics, filtered_df)

    top_left, top_right = st.columns([0.62, 0.38], gap="medium")
    with top_left:
        render_chart_shell("累積損益")
        try:
            st.plotly_chart(
                visualizer.plot_cumulative_pl(analyzed_df.copy()),
                use_container_width=True,
            )
        except Exception as e:
            st.error(f"グラフ描画エラー (累積損益): {e}")

    with top_right:
        render_chart_shell("月別損益")
        try:
            st.plotly_chart(
                visualizer.plot_monthly_stats(analyzed_df.copy()),
                use_container_width=True,
            )
        except Exception as e:
            st.error(f"グラフ描画エラー (月別損益): {e}")

    bottom_left, bottom_right = st.columns(2, gap="medium")
    with bottom_left:
        render_chart_shell(f"勝ちトレード RR分布 / {format_money(base_risk)}")
        try:
            st.plotly_chart(
                visualizer.plot_rr_distribution(analyzed_df.copy(), base_risk),
                use_container_width=True,
            )
        except Exception as e:
            st.error(f"グラフ描画エラー (RR分布): {e}")

    with bottom_right:
        render_chart_shell(f"負けトレード 損失分布 / {format_money(base_risk)}")
        try:
            st.plotly_chart(
                visualizer.plot_loss_distribution(analyzed_df.copy(), base_risk),
                use_container_width=True,
            )
        except Exception as e:
            st.error(f"グラフ描画エラー (損失分布): {e}")

    with st.expander("トレード明細と出力", expanded=False):
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)
        render_downloads(filtered_df, metrics, format_ratio)
