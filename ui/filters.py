from collections import OrderedDict

import pandas as pd
import streamlit as st


PINNED_FILTER_GROUPS = OrderedDict(
    {
        "期間・銘柄": ["月", "通貨", "時間帯"],
        "環境認識": [
            "環境認識（1h）",
            "環境整合性",
            "節目階層",
            "節目種別",
            "キリ番有無",
            "1hMA3本傾き",
            "上位足節目階層",
            "上位足節目種別",
            "上位足節目RR",
        ],
        "エントリー・決済": [
            "セットアップ",
            "セットアップ種別",
            "トリガー",
            "損切",
            "決済",
            "セットアップ成立後時間経過",
            "逆行時大陽陰線有無",
            "逆行値幅",
        ],
        "規律・振り返り": ["規律遵守", "1日1トレード", "規律ミス内容"],
    }
)

OTHER_PRIORITY_COLUMNS = ["勝敗", "重要度", "決済後の感情"]
TEXT_PROPERTY_TYPES = {"title", "rich_text"}
FILTERABLE_PROPERTY_TYPES = {
    "checkbox",
    "created_time",
    "date",
    "formula",
    "multi_select",
    "number",
    "select",
    "status",
    "unique_id",
}
GLOBAL_FILTER_COLUMNS = {"日付"}
INTERNAL_COLUMNS = {"月"}


def clear_filter_state():
    for key in list(st.session_state.keys()):
        if key.startswith("filter::") or key == "date_range":
            del st.session_state[key]


def get_property_types(df):
    return df.attrs.get("notion_property_types", {}) or {}


def get_formula_result_types(df):
    return df.attrs.get("notion_formula_result_types", {}) or {}


def is_missing(value):
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def format_bool_label(value, true_label, false_label):
    if isinstance(value, list):
        return value
    if is_missing(value):
        return "未設定"
    if isinstance(value, bool):
        return true_label if value else false_label

    text = str(value)
    if text.lower() in {"true", "1"}:
        return true_label
    if text.lower() in {"false", "0"}:
        return false_label
    return text


def prepare_filter_frame(df):
    df = df.copy()
    property_types = get_property_types(df)

    for column, prop_type in property_types.items():
        if column in df.columns and column != "日付" and prop_type in {"date", "created_time"}:
            df[column] = pd.to_datetime(df[column], utc=True, format="mixed", errors="coerce")
            df[column] = df[column].dt.tz_convert("Asia/Tokyo").dt.tz_localize(None)

    if "日付" in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df["日付"]):
            df["日付"] = pd.to_datetime(df["日付"], errors="coerce")
        df["月"] = df["日付"].dt.month.fillna(0).astype(int).astype(str) + "月"
        df["月"] = df["月"].replace("0月", "未設定")

    if "規律遵守" in df.columns:
        df["規律遵守"] = df["規律遵守"].apply(
            lambda value: format_bool_label(value, "遵守", "未遵守")
        )

    if "1日1トレード" in df.columns:
        df["1日1トレード"] = df["1日1トレード"].apply(
            lambda value: format_bool_label(value, "達成", "未達成")
        )

    return df


def is_list_column(df, column):
    return df[column].apply(lambda value: isinstance(value, list)).any()


def month_sort_key(value):
    if value == "未設定":
        return 99
    try:
        return int(str(value).replace("月", ""))
    except ValueError:
        return 99


def option_sort_key(value):
    text = str(value)
    if text == "未設定":
        return (1, text)
    return (0, text)


def get_filter_options(df, column):
    if is_list_column(df, column):
        tags = set()
        has_empty = False
        for value in df[column]:
            if isinstance(value, list):
                if not value:
                    has_empty = True
                tags.update(str(item) for item in value)
            elif is_missing(value):
                has_empty = True
            else:
                tags.add(str(value))

        options = sorted(tags)
        if has_empty:
            options.append("未設定")
        return options

    options = df[column].apply(lambda value: "未設定" if is_missing(value) else str(value))
    return sorted(options.unique().tolist(), key=month_sort_key if column == "月" else option_sort_key)


def is_text_property(df, column):
    prop_type = get_property_types(df).get(column)
    if prop_type in TEXT_PROPERTY_TYPES:
        return True

    if prop_type == "formula":
        return get_formula_result_types(df).get(column) == "string"

    fallback_text_columns = {
        "Name",
        "トレードプラン",
        "改善、対策",
        "感情（トレード全体）",
        "気づき、評価",
    }
    return prop_type is None and column in fallback_text_columns


def is_filterable_column(df, column):
    if column in GLOBAL_FILTER_COLUMNS:
        return False
    if column in INTERNAL_COLUMNS:
        return True
    if column not in df.columns or is_text_property(df, column):
        return False

    prop_type = get_property_types(df).get(column)
    if prop_type:
        if prop_type == "formula":
            return get_formula_result_types(df).get(column) in {"boolean", "date", "number"}
        return prop_type in FILTERABLE_PROPERTY_TYPES

    series = df[column]
    if is_list_column(df, column):
        return True
    if pd.api.types.is_bool_dtype(series) or pd.api.types.is_numeric_dtype(series):
        return True
    return column in set().union(*PINNED_FILTER_GROUPS.values(), OTHER_PRIORITY_COLUMNS)


def is_numeric_filter(df, column):
    prop_type = get_property_types(df).get(column)
    formula_type = get_formula_result_types(df).get(column)
    if prop_type in {"number", "unique_id"} or formula_type == "number":
        return True
    if column in INTERNAL_COLUMNS:
        return False
    return pd.api.types.is_numeric_dtype(df[column])


def is_date_filter(df, column):
    prop_type = get_property_types(df).get(column)
    formula_type = get_formula_result_types(df).get(column)
    return prop_type in {"date", "created_time"} or formula_type == "date"


def build_filter_groups(df):
    groups = OrderedDict()
    used_columns = set()

    for group_name, columns in PINNED_FILTER_GROUPS.items():
        available = [column for column in columns if is_filterable_column(df, column)]
        if available:
            groups[group_name] = available
            used_columns.update(available)

    other_columns = []
    for column in OTHER_PRIORITY_COLUMNS:
        if column not in used_columns and is_filterable_column(df, column):
            other_columns.append(column)
            used_columns.add(column)

    for column in df.columns:
        if column not in used_columns and is_filterable_column(df, column):
            other_columns.append(column)
            used_columns.add(column)

    if other_columns:
        groups["その他"] = other_columns

    return groups


def render_date_filter(df):
    if "日付" not in df.columns:
        return None

    valid_dates = df["日付"].dropna()
    if valid_dates.empty:
        return None

    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()
    return st.date_input(
        "日付範囲",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        key="date_range",
    )


def render_value_filter(df, column):
    options = get_filter_options(df, column)
    if not options:
        return None

    selected = st.multiselect(
        column,
        options=options,
        default=[],
        key=f"filter::{column}",
    )
    if selected and len(selected) < len(options):
        return {"kind": "values", "values": selected}
    return None


def render_number_filter(df, column):
    numeric = pd.to_numeric(df[column], errors="coerce").dropna()
    if numeric.empty:
        return render_value_filter(df, column)

    min_value = float(numeric.min())
    max_value = float(numeric.max())
    if min_value == max_value:
        st.caption(f"{column}: {min_value:g}")
        return None

    range_value = st.slider(
        column,
        min_value=min_value,
        max_value=max_value,
        value=(min_value, max_value),
        key=f"filter::{column}::number",
    )
    if range_value[0] != min_value or range_value[1] != max_value:
        return {"kind": "number_range", "min": range_value[0], "max": range_value[1]}
    return None


def render_secondary_date_filter(df, column):
    dates = pd.to_datetime(df[column], errors="coerce").dropna()
    if dates.empty:
        return None

    min_date = dates.min().date()
    max_date = dates.max().date()
    if min_date == max_date:
        st.caption(f"{column}: {min_date}")
        return None

    value = st.date_input(
        column,
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        key=f"filter::{column}::date",
    )
    normalized = normalize_date_range(value)
    if normalized and normalized != (min_date, max_date):
        return {"kind": "date_range", "start": normalized[0], "end": normalized[1]}
    return None


def render_filter_widget(df, column):
    if is_date_filter(df, column):
        return render_secondary_date_filter(df, column)
    if is_numeric_filter(df, column):
        return render_number_filter(df, column)
    return render_value_filter(df, column)


def render_filter_controls(df):
    selected_filters = {}

    render_panel_heading_inline("FILTER", "条件")
    date_range = render_date_filter(df)

    for group_name, columns in build_filter_groups(df).items():
        with st.expander(group_name, expanded=(group_name == "期間・銘柄")):
            for column in columns:
                filter_spec = render_filter_widget(df, column)
                if filter_spec:
                    selected_filters[column] = filter_spec

    return selected_filters, date_range


def render_panel_heading_inline(eyebrow, title):
    st.markdown(
        f"""
        <div class="panel-heading">
            <div class="eyebrow">{eyebrow}</div>
            <div class="title">{title}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def normalize_date_range(date_range):
    if not date_range:
        return None
    if isinstance(date_range, tuple) and len(date_range) == 2:
        return date_range
    if isinstance(date_range, list) and len(date_range) == 2:
        return tuple(date_range)
    return None


def list_value_matches(value, selected):
    selected_set = set(str(item) for item in selected)
    if isinstance(value, list):
        if not value:
            return "未設定" in selected_set
        return bool(set(str(item) for item in value) & selected_set)
    if is_missing(value):
        return "未設定" in selected_set
    return str(value) in selected_set


def apply_value_filter(filtered_df, column, values):
    if is_list_column(filtered_df, column):
        return filtered_df[filtered_df[column].apply(lambda value: list_value_matches(value, values))]

    normalized = filtered_df[column].apply(lambda value: "未設定" if is_missing(value) else str(value))
    return filtered_df[normalized.isin([str(item) for item in values])]


def apply_selected_filters(df, selected_filters, date_range):
    filtered_df = df.copy()

    for column, filter_spec in selected_filters.items():
        if column not in filtered_df.columns or not filter_spec:
            continue

        kind = filter_spec.get("kind")
        if kind == "values":
            filtered_df = apply_value_filter(filtered_df, column, filter_spec.get("values", []))
        elif kind == "number_range":
            numeric = pd.to_numeric(filtered_df[column], errors="coerce")
            filtered_df = filtered_df[
                numeric.between(filter_spec["min"], filter_spec["max"], inclusive="both")
            ]
        elif kind == "date_range":
            dates = pd.to_datetime(filtered_df[column], errors="coerce").dt.date
            filtered_df = filtered_df[
                (dates >= filter_spec["start"]) & (dates <= filter_spec["end"])
            ]

    normalized_range = normalize_date_range(date_range)
    if normalized_range and "日付" in filtered_df.columns:
        start_date, end_date = normalized_range
        filtered_df = filtered_df[
            (filtered_df["日付"].dt.date >= start_date)
            & (filtered_df["日付"].dt.date <= end_date)
        ]

    return filtered_df


def build_active_filter_labels(df, selected_filters, date_range):
    labels = []

    normalized_range = normalize_date_range(date_range)
    if normalized_range and "日付" in df.columns:
        valid_dates = df["日付"].dropna()
        if not valid_dates.empty:
            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()
            start_date, end_date = normalized_range
            if start_date != min_date or end_date != max_date:
                labels.append(f"日付: {start_date} - {end_date}")

    for column, filter_spec in selected_filters.items():
        kind = filter_spec.get("kind")
        if kind == "values":
            selected = filter_spec.get("values", [])
            visible = ", ".join(str(item) for item in selected[:3])
            hidden_count = len(selected) - 3
            if hidden_count > 0:
                visible = f"{visible} 他{hidden_count}"
            labels.append(f"{column}: {visible}")
        elif kind == "number_range":
            labels.append(f"{column}: {filter_spec['min']:g} - {filter_spec['max']:g}")
        elif kind == "date_range":
            labels.append(f"{column}: {filter_spec['start']} - {filter_spec['end']}")

    return labels
