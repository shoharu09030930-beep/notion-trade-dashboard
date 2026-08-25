import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


COLORS = {
    "bg": "#0a1113",
    "paper": "rgba(0,0,0,0)",
    "grid": "#1e2c31",
    "text": "#e7eef1",
    "muted": "#87979e",
    "blue": "#4fd8cf",
    "green": "#4fe38a",
    "red": "#ff5f5f",
    "amber": "#ffbd3f",
}


def empty_figure(height=320):
    fig = go.Figure()
    return apply_chart_theme(fig, height=height)


def apply_chart_theme(fig, height=320, top_margin=18):
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=top_margin, b=12),
        plot_bgcolor=COLORS["bg"],
        paper_bgcolor=COLORS["paper"],
        font=dict(color=COLORS["text"], size=12),
        title=None,
        xaxis=dict(showgrid=False, zeroline=False, color=COLORS["muted"]),
        yaxis=dict(showgrid=True, gridcolor=COLORS["grid"], zeroline=False, color=COLORS["muted"]),
        coloraxis_showscale=False,
        hoverlabel=dict(bgcolor="#151a21", font_color=COLORS["text"], bordercolor=COLORS["grid"]),
    )
    fig.update_xaxes(title=None)
    fig.update_yaxes(title=None)
    return fig


def padded_range(values, top_ratio=0.2):
    clean = pd.Series(values).dropna()
    if clean.empty:
        return None

    min_value = float(clean.min())
    max_value = float(clean.max())
    if min_value == max_value:
        if max_value == 0:
            return [-1, 1]
        pad = abs(max_value) * top_ratio
        return [min(0, min_value - pad), max_value + pad]

    span = max_value - min_value
    upper = max_value + span * top_ratio
    lower = min_value - span * 0.08 if min_value < 0 else min(0, min_value)
    return [lower, upper]


def plot_cumulative_pl(df):
    """
    累積損益のラインチャートを描画
    """
    if df.empty or "累積損益" not in df.columns or "日付" not in df.columns:
        return empty_figure(height=390)

    df = df.copy()
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["日付"],
            y=df["累積損益"],
            mode="lines",
            line=dict(color=COLORS["blue"], width=2.6, shape="linear"),
            hovertemplate="%{x|%Y-%m-%d}<br>累積損益: ¥%{y:,.0f}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="¥", separatethousands=True)
    return apply_chart_theme(fig, height=430)


def plot_monthly_stats(df):
    """
    月別損益のバーチャート
    """
    if df.empty or "日付" not in df.columns or "損益" not in df.columns:
        return empty_figure(height=390)

    df = df.copy()
    if df["日付"].dt.tz is not None:
        df["日付"] = df["日付"].dt.tz_localize(None)

    df["年月"] = df["日付"].dt.to_period("M").astype(str)
    monthly_pl = df.groupby("年月")["損益"].sum().reset_index()

    fig = px.bar(
        monthly_pl,
        x="年月",
        y="損益",
        color="損益",
        color_continuous_scale=[COLORS["red"], COLORS["amber"], COLORS["green"]],
        color_continuous_midpoint=0,
        text="損益",
    )
    fig.update_traces(
        texttemplate="¥%{y:,.0f}",
        textposition="outside",
        textfont=dict(size=11),
        cliponaxis=False,
        hovertemplate="%{x}<br>損益: ¥%{y:,.0f}<extra></extra>",
    )
    fig.update_yaxes(tickprefix="¥", separatethousands=True, range=padded_range(monthly_pl["損益"], 0.24))
    fig.update_xaxes(type="category")
    return apply_chart_theme(fig, height=430, top_margin=46)


def plot_rr_distribution(df, base_risk):
    """
    基準リスク額に対する勝ちトレードの実効RR分布バーチャート
    """
    if df.empty or base_risk <= 0:
        return empty_figure(height=320)

    df = df.copy()
    if "利益" in df.columns and "損失" in df.columns:
        real_profit = np.where((df["利益"] == 0) & (df["損益"] > 0), df["損益"], df["利益"])
    else:
        real_profit = np.where(df["損益"] > 0, df["損益"], 0)

    wins_mask = real_profit > 0
    wins_df = df[wins_mask].copy()

    if wins_df.empty:
        return empty_figure(height=320)

    wins_df["実効RR"] = real_profit[wins_mask] / base_risk

    bins = [0, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 10.0, float("inf")]
    labels = ["1.0以下", "1.0〜1.5", "1.5〜2.0", "2.0〜3.0", "3.0〜4.0", "4.0〜5.0", "5.0〜10.0", "10.0以上"]

    wins_df["RR階級"] = pd.cut(wins_df["実効RR"], bins=bins, labels=labels, right=False)
    counts = wins_df["RR階級"].value_counts().reindex(labels).fillna(0).reset_index()
    counts.columns = ["RR階級", "件数"]

    total_wins = counts["件数"].sum()
    if total_wins > 0:
        counts["割合"] = (counts["件数"] / total_wins * 100).round(1)
        counts["表示テキスト"] = counts["件数"].astype(int).astype(str) + " (" + counts["割合"].astype(str) + "%)"
    else:
        counts["表示テキスト"] = counts["件数"].astype(int).astype(str)

    fig = px.bar(
        counts,
        x="RR階級",
        y="件数",
        text="表示テキスト",
        color_discrete_sequence=[COLORS["green"]],
    )
    fig.update_traces(
        textposition="outside",
        textfont=dict(size=12),
        cliponaxis=False,
        hovertemplate="%{x}<br>件数: %{y}<extra></extra>",
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(range=padded_range(counts["件数"], 0.32))
    return apply_chart_theme(fig, height=350, top_margin=42)


def plot_loss_distribution(df, base_risk):
    """
    基準リスク額に対する負けトレードの損失倍率分布バーチャート
    """
    if df.empty or base_risk <= 0:
        return empty_figure(height=320)

    df = df.copy()
    if "利益" in df.columns and "損失" in df.columns:
        real_loss = np.where((df["損失"] == 0) & (df["損益"] < 0), abs(df["損益"]), abs(df["損失"]))
    else:
        real_loss = np.where(df["損益"] < 0, abs(df["損益"]), 0)

    losses_mask = real_loss > 0
    losses_df = df[losses_mask].copy()

    if losses_df.empty:
        return empty_figure(height=320)

    losses_df["損失倍率"] = real_loss[losses_mask] / base_risk

    bins = [0, 0.5, 0.8, 1.0, 1.2, 1.5, float("inf")]
    labels = ["0.5未満", "0.5〜0.8", "0.8〜1.0", "1.0〜1.2", "1.2〜1.5", "1.5以上"]

    losses_df["リスク階級"] = pd.cut(losses_df["損失倍率"], bins=bins, labels=labels, right=False)
    counts = losses_df["リスク階級"].value_counts().reindex(labels).fillna(0).reset_index()
    counts.columns = ["リスク階級", "件数"]

    total_losses = counts["件数"].sum()
    if total_losses > 0:
        counts["割合"] = (counts["件数"] / total_losses * 100).round(1)
        counts["表示テキスト"] = counts["件数"].astype(int).astype(str) + " (" + counts["割合"].astype(str) + "%)"
    else:
        counts["表示テキスト"] = counts["件数"].astype(int).astype(str)

    fig = px.bar(
        counts,
        x="リスク階級",
        y="件数",
        text="表示テキスト",
        color_discrete_sequence=[COLORS["red"]],
    )
    fig.update_traces(
        textposition="outside",
        textfont=dict(size=12),
        cliponaxis=False,
        hovertemplate="%{x}<br>件数: %{y}<extra></extra>",
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(range=padded_range(counts["件数"], 0.32))
    return apply_chart_theme(fig, height=350, top_margin=42)
