# Notion Trade Analytics Dashboard

Notionデータベースに記録したトレード履歴をAPIで取得し、条件別の集計・グラフ・明細として確認するStreamlitアプリです。

![Notion Trade Analytics Dashboard](docs/screenshot.png)

## 主な機能

- 過去検証と実トレードのデータベースを切り替え
- Notion APIから全ページを取得
- 日付・銘柄・時間帯・環境認識・エントリー条件などを絞り込み
- 勝率、リスクリワード、損益、ドローダウンなどを集計
- 累積損益、月別損益、条件別分布を可視化
- フィルター後のトレード明細を確認

## セットアップ

Python 3.11以降を推奨します。

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
streamlit run app.py
```

`.streamlit/secrets.toml` に、自分のNotionインテグレーションとデータベースIDを設定します。

```toml
NOTION_TOKEN = "secret_xxx"
DATABASE_ID = "過去検証データベースのID"
DATABASE_ID_REAL = "実トレードデータベースのID"
```

Notion側では、対象データベースを作成したインテグレーションへ共有してください。トークンや実データはリポジトリへ含めません。

## データ項目

アプリはNotionのプロパティを動的に読み取ります。`日付`、`損益`、`利益`、`損失`、`勝敗` がある場合は、日付順の並び替えや数値集計を行います。その他の選択・複数選択・数値・数式プロパティはフィルター候補として利用できます。

## 技術構成

- Python / Streamlit
- Notion API
- pandas
- Plotly

## 注意事項

画面例にはデモ用の表示を含みます。集計結果は記録データの品質と入力ルールに依存します。本アプリは投資助言や利益を保証するものではありません。
