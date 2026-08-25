import pandas as pd
import requests
import streamlit as st
import time

@st.cache_data(ttl=600)  # 10分間キャッシュ
def load_data(database_id, api_token):
    """
    Notionからデータを取得し、Pandas DataFrameに変換する
    (notion-clientライブラリの不具合回避のため、requestsで直接実装)
    """
    if not database_id or not api_token:
        return pd.DataFrame()

    # IDのクリーニング
    database_id = extract_database_id(database_id)

    # API設定
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json"
    }

    url = f"https://api.notion.com/v1/databases/{database_id}/query"
    schema_url = f"https://api.notion.com/v1/databases/{database_id}"
    property_types = {}
    formula_result_types = {}

    try:
        schema_response = requests.get(schema_url, headers=headers)
        if schema_response.status_code == 200:
            schema_data = schema_response.json()
            property_types = {
                name: prop.get("type")
                for name, prop in schema_data.get("properties", {}).items()
            }
    except Exception:
        # Schema metadata is only used for filter UI. Data loading can continue without it.
        property_types = {}
    
    results = []
    has_more = True
    start_cursor = None
    
    # ページネーション対応で全件取得
    while has_more:
        try:
            payload = {"page_size": 100}
            if start_cursor:
                payload["start_cursor"] = start_cursor

            response = requests.post(url, json=payload, headers=headers)
            
            if response.status_code != 200:
                st.error(f"Notion API Error: HTTP {response.status_code}")
                return pd.DataFrame()
            
            data = response.json()
            results.extend(data.get("results", []))
            
            has_more = data.get("has_more", False)
            start_cursor = data.get("next_cursor")
            
            # APIレート制限への配慮
            time.sleep(0.1)

        except Exception as e:
            st.error(f"Connection Error: {e}")
            return pd.DataFrame()

    # データ整形
    data_list = []
    for page in results:
        props = page.get("properties", {})
        row = {}
        
        # 汎用プロパティ抽出関数
        def get_prop_value(col_name, prop_data):
            if not prop_data:
                return None
            p_type = prop_data.get("type")
            
            if p_type == "title":
                return prop_data["title"][0]["plain_text"] if prop_data.get("title") else ""
            elif p_type == "rich_text":
                return prop_data["rich_text"][0]["plain_text"] if prop_data.get("rich_text") else ""
            elif p_type == "number":
                return prop_data.get("number")
            elif p_type == "select":
                return prop_data["select"]["name"] if prop_data.get("select") else None
            elif p_type == "multi_select":
                return [x["name"] for x in prop_data["multi_select"]]
            elif p_type == "date":
                return prop_data["date"]["start"] if prop_data.get("date") else None
            elif p_type == "checkbox":
                return prop_data.get("checkbox")
            elif p_type == "formula":
                f_type = prop_data["formula"]["type"]
                formula_result_types[col_name] = f_type
                return prop_data["formula"].get(f_type)
            elif p_type == "status":
                return prop_data["status"]["name"] if prop_data.get("status") else None
            elif p_type == "unique_id":
                return prop_data["unique_id"].get("number") if prop_data.get("unique_id") else None
            elif p_type == "created_time":
                return prop_data.get("created_time")
            return None

        # すべてのプロパティを動的に取得
        for col_name, prop_data in props.items():
            if col_name not in property_types:
                property_types[col_name] = prop_data.get("type")
            row[col_name] = get_prop_value(col_name, prop_data)
        
        data_list.append(row)

    df = pd.DataFrame(data_list)
    
    # 型変換
    if "日付" in df.columns:
        # 時間なしと時間付き（タイムゾーンあり）が混在していてもエラーにならないよう、一旦UTCとしてパースする
        df["日付"] = pd.to_datetime(df["日付"], utc=True, format='mixed', errors='coerce')
        # 分析アプリの既存の挙動に合わせるため、日本時間(JST)に変換後、タイムゾーン情報を削除する
        df["日付"] = df["日付"].dt.tz_convert('Asia/Tokyo').dt.tz_localize(None)
        df = df.sort_values(by="日付")

    # 数値化対象カラム (損切・決済はテキストカテゴリとして扱うため除外)
    num_cols = ["損益", "利益", "損失"]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    if "勝敗" in df.columns:
        df["勝敗"] = df["勝敗"].astype(str)

    df.attrs["notion_property_types"] = property_types
    df.attrs["notion_formula_result_types"] = formula_result_types

    return df

def extract_database_id(input_str):
    """
    NotionのURLや文字列からデータベースID (32文字のHex) を抽出する
    """
    if not input_str:
        return ""
    
    import re
    # Hyphenated UUID
    if re.fullmatch(r"[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}", input_str):
        return input_str
        
    # Remove query string
    clean_str = input_str.split("?")[0]
    # Get last part
    last_part = clean_str.split("/")[-1]
    
    # Extract 32 char hex from end
    match = re.search(r"([a-fA-F0-9]{32})$", last_part)
    if match:
        return match.group(1)
        
    return input_str
