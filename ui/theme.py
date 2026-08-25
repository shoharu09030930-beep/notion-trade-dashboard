from html import escape

import streamlit as st


CSS = """
<style>
:root {
    --app-bg: #060b0d;
    --panel: #0f171a;
    --panel-soft: #142024;
    --panel-strong: #19262b;
    --line: #223238;
    --line-soft: #18262b;
    --text: #e7eef1;
    --muted: #87979e;
    --faint: #65757c;
    --green: #4fe38a;
    --red: #ff5f5f;
    --amber: #ffbd3f;
    --cyan: #4fd8cf;
}

.stApp {
    background: #060b0d;
    color: var(--text);
}

.block-container {
    max-width: none;
    width: 100%;
    padding-left: 1rem;
    padding-right: 1rem;
    padding-top: 4.75rem;
    padding-bottom: 2rem;
}

h1, h2, h3, p, label, span {
    letter-spacing: 0;
}

[data-testid="stVerticalBlock"] {
    gap: 0.85rem;
}

.app-header {
    border: 1px solid var(--line);
    background: rgba(9, 15, 17, 0.98);
    border-radius: 8px;
    padding: 13px 16px;
    margin-bottom: 10px;
}

.app-header-row {
    display: flex;
    justify-content: space-between;
    gap: 16px;
    align-items: flex-start;
}

.kicker {
    color: var(--cyan);
    font-size: 9px;
    font-weight: 700;
    line-height: 1.2;
}

.app-title {
    margin: 2px 0 0;
    color: var(--text);
    font-size: 21px;
    line-height: 1.15;
    font-weight: 760;
}

.status-strip {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 8px;
}

.status-pill, .filter-chip {
    border: 1px solid var(--line);
    background: rgba(16, 25, 28, 0.9);
    border-radius: 999px;
    color: var(--muted);
    display: inline-flex;
    align-items: center;
    min-height: 26px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 650;
    white-space: nowrap;
}

.status-pill strong {
    color: var(--text);
    font-weight: 760;
    margin-left: 6px;
}

.panel-heading {
    border: 1px solid var(--line);
    background: rgba(13, 21, 24, 0.96);
    border-radius: 8px;
    padding: 11px 12px 10px;
    margin-bottom: 4px;
}

.panel-heading .eyebrow {
    color: var(--cyan);
    font-size: 9px;
    font-weight: 760;
}

.panel-heading .title {
    color: var(--text);
    font-size: 14px;
    font-weight: 760;
    margin-top: 2px;
}

.filter-bar {
    border: 1px solid var(--line-soft);
    background: rgba(7, 12, 14, 0.78);
    border-radius: 8px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    padding: 10px;
}

.filter-chip {
    color: var(--text);
    border-color: rgba(79, 216, 207, 0.28);
    background: rgba(79, 216, 207, 0.08);
}

.filter-chip.neutral {
    color: var(--muted);
    border-color: var(--line);
    background: rgba(27, 34, 44, 0.64);
}

.metric-card {
    border: 1px solid var(--line);
    background: rgba(10, 17, 19, 0.96);
    border-radius: 8px;
    padding: 11px 12px;
    min-height: 84px;
}

.metric-card .label {
    color: var(--muted);
    font-size: 10px;
    font-weight: 690;
}

.metric-card .value {
    color: var(--text);
    font-size: 20px;
    font-weight: 780;
    line-height: 1.25;
    margin-top: 6px;
    word-break: keep-all;
}

.metric-card .note {
    color: var(--faint);
    font-size: 10px;
    margin-top: 5px;
}

.metric-card.green .value { color: var(--green); }
.metric-card.red .value { color: var(--red); }
.metric-card.amber .value { color: var(--amber); }
.metric-card.cyan .value { color: var(--text); }

.chart-title {
    color: var(--text);
    font-size: 12px;
    font-weight: 760;
    margin: 6px 0 -2px;
}

.empty-state {
    border: 1px solid var(--line);
    background: rgba(16, 20, 26, 0.92);
    border-radius: 8px;
    color: var(--muted);
    padding: 18px;
}

[data-testid="stExpander"] {
    border: 1px solid var(--line);
    background: rgba(12, 20, 23, 0.94);
    border-radius: 8px;
}

[data-testid="stExpander"] details {
    border: 0;
}

[data-testid="stRadio"] label,
[data-testid="stNumberInput"] label,
[data-testid="stDateInput"] label,
[data-testid="stMultiSelect"] label {
    color: var(--muted);
    font-size: 10px;
    font-weight: 680;
}

.stButton button {
    border-radius: 7px;
    border: 1px solid var(--line);
    min-height: 34px;
    font-weight: 720;
    font-size: 12px;
}

[data-testid="stPlotlyChart"] {
    border: 1px solid var(--line);
    background: rgba(10, 17, 19, 0.92);
    border-radius: 8px;
    padding: 8px;
}

@media (max-width: 900px) {
    .app-header-row {
        display: block;
    }

    .status-strip {
        justify-content: flex-start;
        margin-top: 12px;
    }

    .app-title {
        font-size: 24px;
    }
}
</style>
"""


def inject_global_styles():
    st.markdown(CSS, unsafe_allow_html=True)


def format_status_value(value):
    if isinstance(value, (int, float)):
        return f"{value:,.0f}"
    return str(value)


def render_app_header(title, source_label, total_count, filtered_count, base_risk):
    risk_text = f"¥{base_risk:,.0f}" if isinstance(base_risk, (int, float)) else str(base_risk)
    html = f"""
    <div class="app-header">
        <div class="app-header-row">
            <div>
                <div class="kicker">TRADE ANALYTICS</div>
                <div class="app-title">{escape(title)}</div>
            </div>
            <div class="status-strip">
                <div class="status-pill">データ<strong>{escape(source_label)}</strong></div>
                <div class="status-pill">表示<strong>{filtered_count:,}/{total_count:,}</strong></div>
                <div class="status-pill">1R<strong>{escape(risk_text)}</strong></div>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_panel_heading(eyebrow, title):
    st.markdown(
        f"""
        <div class="panel-heading">
            <div class="eyebrow">{escape(eyebrow)}</div>
            <div class="title">{escape(title)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_active_filter_bar(active_filters):
    if not active_filters:
        chips = '<span class="filter-chip neutral">フィルタなし</span>'
    else:
        visible = active_filters[:12]
        chips = "".join(f'<span class="filter-chip">{escape(label)}</span>' for label in visible)
        hidden_count = len(active_filters) - len(visible)
        if hidden_count > 0:
            chips += f'<span class="filter-chip neutral">他 {hidden_count} 件</span>'

    st.markdown(f'<div class="filter-bar">{chips}</div>', unsafe_allow_html=True)


def render_metric_card(label, value, note="", tone="cyan"):
    st.markdown(
        f"""
        <div class="metric-card {escape(tone)}">
            <div class="label">{escape(label)}</div>
            <div class="value">{escape(value)}</div>
            <div class="note">{escape(note)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_chart_shell(title):
    st.markdown(f'<div class="chart-title">{escape(title)}</div>', unsafe_allow_html=True)
