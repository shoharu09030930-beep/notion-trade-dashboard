import pandas as pd
import numpy as np
import re

def calculate_metrics(df):
    """
    フィルタリングされたDataFrameから主要指標を計算する
    「勝敗」が未入力の場合は「損益」の正負から自動判定する
    """
    metrics = {
        "勝率": 0,
        "RR": 0,
        "PF": 0,
        "最大DD金額": 0,
        "最大DD_pips": 0,
        "平均保有時間": "N/A",
        "総損益": 0,
        "トレード数": len(df)
    }

    if df.empty:
        return metrics, df

    # --- 利益・損失額の算出 ---
    # 「利益」「損失」カラムがあれば優先し、0や空欄の場合は「損益」から補完する
    if "利益" in df.columns and "損失" in df.columns:
        # 利益が0かつ損益がプラスなら損益を採用、それ以外は利益カラムの値
        real_profit = np.where((df["利益"] == 0) & (df["損益"] > 0), df["損益"], df["利益"])
        # 損失が0かつ損益がマイナスなら損益の絶対値を採用、それ以外は損失カラムの絶対値
        real_loss = np.where((df["損失"] == 0) & (df["損益"] < 0), abs(df["損益"]), abs(df["損失"]))
    else:
        # カラムがない場合のフォールバック
        real_profit = np.where(df["損益"] > 0, df["損益"], 0)
        real_loss = np.where(df["損益"] < 0, abs(df["損益"]), 0)

    # --- 勝敗の判定とカウント ---
    # 金額ベースで勝ち・負けを判定
    wins_mask = real_profit > 0
    losses_mask = real_loss > 0

    win_count = wins_mask.sum()
    loss_count = losses_mask.sum()
    trade_count = len(df)
    
    # 損益が0のトレード（建値撤退や未約定）を除外した実質トレード数
    valid_trades = win_count + loss_count

    # 勝率 (引き分けを除外)
    if valid_trades > 0:
        metrics["勝率"] = (win_count / valid_trades) * 100
    else:
        metrics["勝率"] = 0
        
    # トレード数も実質トレード数に合わせるか、全件にするか
    # ここでは「決済済み実トレード数」として valid_trades を採用する
    metrics["トレード数"] = valid_trades
    metrics["全検証数"] = trade_count  # 念のため元の件数も保持
    
    # --- PF & RR ---
    total_profit = real_profit.sum()
    total_loss = real_loss.sum()

    # PF
    if total_loss > 0:
        metrics["PF"] = total_profit / total_loss
    else:
        metrics["PF"] = 0
    
    # RR (Avg Profit / Avg Loss)
    avg_profit = total_profit / win_count if win_count > 0 else 0
    avg_loss = total_loss / loss_count if loss_count > 0 else 0
    
    if avg_loss > 0:
        metrics["RR"] = avg_profit / avg_loss
    else:
        metrics["RR"] = 0
        
    metrics["総損益"] = df["損益"].sum()

    # --- 最大ドローダウン ---
    df["累積損益"] = df["損益"].cumsum()
    df["累積MAX"] = df["累積損益"].cummax()
    df["DD"] = df["累積損益"] - df["累積MAX"]
    
    metrics["最大DD金額"] = df["DD"].min()

    # --- 平均保有時間 ---
    if "保有時間" in df.columns:
        df["保有時間分"] = df["保有時間"].apply(parse_holding_time)
        valid_times = df["保有時間分"].dropna()
        # 0分のみのレコードを除外して平均を計算
        valid_times = valid_times[valid_times > 0]
        if not valid_times.empty:
            avg_minutes = valid_times.mean()
            metrics["平均保有時間"] = format_minutes(avg_minutes)

    return metrics, df

def parse_holding_time(val):
    """
    保有時間文字列を「分」単位の数値に変換する
    対応フォーマット例: 
      "1h 30m", "1時間 30分", "0時間 0分", "90m", "1:30" (h:m), 数値(分)
    """
    if pd.isna(val) or val == "":
        return None
    
    val_str = str(val).strip()
    
    # 数値のみの場合は分とみなす
    try:
        return float(val_str)
    except:
        pass

    total_minutes = 0
    
    # "1時間 30分" or "1h 30m" or "0時間 0分" pattern
    hours = re.search(r'(\d+)\s*(h|時間)', val_str, re.IGNORECASE)
    mins = re.search(r'(\d+)\s*(m(?!a)|分)', val_str, re.IGNORECASE)
    
    if hours:
        total_minutes += int(hours.group(1)) * 60
    if mins:
        total_minutes += int(mins.group(1))
        
    if hours or mins:
        return total_minutes
    
    # "1:30" pattern
    colon_match = re.search(r'(\d+):(\d+)', val_str)
    if colon_match:
        return int(colon_match.group(1)) * 60 + int(colon_match.group(2))
        
    return None

def format_minutes(minutes):
    """
    分を "Xh Ym" 形式に変換
    """
    h = int(minutes // 60)
    m = int(minutes % 60)
    if h > 0:
        return f"{h}h {m}m"
    return f"{m}m"
