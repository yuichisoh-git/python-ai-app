# CLAUDE.md

このファイルは、このリポジトリ内のコードを扱う際に Claude Code（claude.ai/code）が参照するためのガイドです。

## コマンド

```bash
# 依存関係のインストール
pip install -r requirements.txt

# アプリの起動
streamlit run app.py

# ポートを指定して起動
streamlit run app.py --server.port 8502
```

## アーキテクチャ

本プロジェクトは単一ファイルの Streamlit アプリケーション（`app.py`）です。UI、ロジック、プロンプト設計はすべてこの1ファイルに集約されています。

**処理の流れ:**
1. 起動時に `load_dotenv()` が `.env` から `GEMINI_API_KEY` を読み込む
2. サイドバーに API キー入力欄（環境変数の値で事前入力）と、ツール選択用のラジオボタンを表示する
3. `if not api_key: st.stop()` により、キーが無い場合は以降のツール UI を表示しない（何も描画されない）
4. 選択されたツールは `TOOLS` 辞書を通じて短い文字列（`"blog"`, `"email"` など）として保持され、メイン領域では該当する `if/elif` ブロックを描画する
5. 各ツールのブロックで日本語のプロンプト文字列を組み立てて `generate()` を呼び出し、内部で `genai.GenerativeModel.generate_content()` を実行する

**主要関数:**
- `generate(api_key, prompt, model_name)` — 生成処理を try/except でラップし、レスポンステキストまたは `❌ エラー...` 形式の文字列を返す

**デフォルトモデル:** `gemini-2.5-flash`（2026年4月時点で動作確認済み）。

**スタイル:** `st.markdown(unsafe_allow_html=True)` で小さな `<style>` ブロックを注入し、`.tool-header`、`.tool-desc`、`.result-box` を定義しています。結果表示は、ブログのように Markdown を多用する出力では `st.markdown(result)`、メールや翻訳のようなプレーンテキスト寄りの出力では `st.markdown(f'<div class="result-box">{result}</div>', ...)` を使い分けています。

## Gemini SDK に関する注意点

**必ず `google-genai`（新SDK）を使うこと。`google-generativeai`（旧SDK）は使わない。**

旧SDK は API v1beta を使うため、新しいモデルが軒並み「見つからない」エラーになる。

```bash
pip install google-genai
```

```python
# 正しい import
from google import genai

# 正しい呼び出し方
client = genai.Client(api_key=api_key)
response = client.models.generate_content(model=model_name, contents=prompt)
```

- 使用モデル: `gemini-2.5-flash`（2026年4月時点で動作確認済み）
- `gemini-2.0-flash` は新規ユーザー向けに廃止済みのため使わない
- モデル名が変わった場合は [Google AI Studio](https://aistudio.google.com) で確認する

## 環境変数

`.env.example` を `.env` にコピーし、`GEMINI_API_KEY` を設定してください。キーは実行時にサイドバーから直接入力することもできます。
