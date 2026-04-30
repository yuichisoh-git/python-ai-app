import streamlit as st
from google import genai
import os
import html
import time
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()

st.set_page_config(
    page_title="AI ライティングツール",
    page_icon="✍️",
    layout="wide",
)

# ─── CSS ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .tool-header { font-size: 1.5rem; font-weight: 700; margin-bottom: 0.25rem; }
    .tool-desc   { color: #888; font-size: 0.9rem; margin-bottom: 1.5rem; }
    .result-box  {
        background: #f8f9fa; border: 1px solid #e0e0e0;
        border-radius: 8px; padding: 1rem; white-space: pre-wrap;
        font-size: 0.95rem; line-height: 1.7;
    }
    .stButton > button { width: 100%; }
</style>
""", unsafe_allow_html=True)


# ─── Gemini セットアップ ──────────────────────────────────────────────────────
def generate(api_key: str, prompt: str, model_name: str = "gemini-2.5-flash") -> str:
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=model_name, contents=prompt)
        return response.text
    except Exception as e:
        logger.error("Gemini API error: %s", e)
        return "❌ 生成中にエラーが発生しました。しばらくしてから再試行してください。"


# ─── レート制限 ──────────────────────────────────────────────────────────────
def can_make_request() -> bool:
    now = time.time()
    s = st.session_state
    if "rl_last" not in s:
        s.rl_last, s.rl_count, s.rl_window = 0, 0, now
    if now - s.rl_window > 3600:
        s.rl_count, s.rl_window = 0, now
    if now - s.rl_last < 3.0 or s.rl_count >= 50:
        return False
    s.rl_last, s.rl_count = now, s.rl_count + 1
    return True


# ─── サイドバー ───────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("✍️ AI ライティングツール")
    st.divider()

    env_key = os.getenv("GEMINI_API_KEY", "")
    if env_key:
        st.caption("✅ 環境変数からAPIキーを読み込み済み")
        override = st.text_input(
            "別のキーで上書き（任意）",
            type="password",
            placeholder="変更しない場合は空欄",
        )
        api_key = override if override else env_key
    else:
        api_key = st.text_input(
            "Gemini API キー",
            type="password",
            placeholder="AIza...",
        )

    st.divider()

    TOOLS = {
        "📝 ブログ記事執筆":     "blog",
        "📧 メール返信文作成":   "email",
        "📋 文章要約":           "summary",
        "🎨 文体・トーン調整":   "tone",
        "🌐 日英翻訳":           "translate",
        "💡 タイトル・見出し生成": "title",
        "🔍 文章校正・改善":     "proofread",
    }

    tool_label = st.radio("ツールを選択", list(TOOLS.keys()), label_visibility="collapsed")
    tool = TOOLS[tool_label]

    st.divider()
    st.caption("Powered by Google Gemini API")


# ─── API キー未設定チェック ────────────────────────────────────────────────────
if not api_key:
    st.warning("サイドバーに Gemini API キーを入力してください。")
    st.stop()


# ─── 各ツール UI ──────────────────────────────────────────────────────────────

# ── ブログ記事執筆 ──
if tool == "blog":
    st.markdown('<div class="tool-header">📝 ブログ記事執筆</div>', unsafe_allow_html=True)
    st.markdown('<div class="tool-desc">テーマや条件を入力すると、構成付きのブログ記事を生成します。</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        topic = st.text_input("記事のテーマ・タイトル", placeholder="例: 睡眠の質を高める7つの習慣")
        target = st.text_input("ターゲット読者", placeholder="例: 30代の会社員、健康に関心がある人")
    with col2:
        tone = st.selectbox("文体・トーン", ["です・ます調（丁寧）", "だ・である調（硬め）", "フレンドリーで親しみやすい", "専門的・詳細"])
        length = st.selectbox("文字数の目安", ["500字程度", "1000字程度", "2000字程度", "3000字以上"])

    keywords = st.text_input("含めたいキーワード（任意）", placeholder="例: 睡眠、ブルーライト、メラトニン")
    extra = st.text_area("その他の指示（任意）", placeholder="例: 見出しを入れてほしい、具体例を多く入れてほしい", height=80, max_chars=500)

    if st.button("✨ 記事を生成する", type="primary"):
        if not topic:
            st.warning("テーマを入力してください。")
        elif not can_make_request():
            st.warning("リクエストが多すぎます。しばらくしてから再試行してください。")
        else:
            prompt = f"""以下の条件でブログ記事を日本語で書いてください。

テーマ: {topic}
ターゲット読者: {target or "一般読者"}
文体: {tone}
文字数: {length}
キーワード: {keywords or "特になし"}
追加指示: {extra or "特になし"}

記事は見出し（H2, H3）を使って構成してください。読みやすく、価値ある内容にしてください。"""
            with st.spinner("記事を生成中..."):
                result = generate(api_key, prompt)
            st.markdown("### 生成された記事")
            st.markdown(result)


# ── メール返信文作成 ──
elif tool == "email":
    st.markdown('<div class="tool-header">📧 メール返信文作成</div>', unsafe_allow_html=True)
    st.markdown('<div class="tool-desc">受け取ったメールを貼り付けると、適切な返信文を作成します。</div>', unsafe_allow_html=True)

    received = st.text_area("受け取ったメール本文", height=200, max_chars=3000, placeholder="ここに受け取ったメールを貼り付けてください...")
    col1, col2 = st.columns(2)
    with col1:
        intent = st.text_input("返信の意図・要点", placeholder="例: 承諾する、日程を提案する、丁重に断る")
        tone_email = st.selectbox("トーン", ["丁寧・ビジネスライク", "フォーマル", "フレンドリー", "簡潔に"])
    with col2:
        sender_name = st.text_input("送信者名（自分の名前）", placeholder="例: 山田 太郎")
        extra_email = st.text_area("追加で含めたい内容", placeholder="例: 次回の会議の日程は○○を希望", height=80, max_chars=500)

    if st.button("✨ 返信文を生成する", type="primary"):
        if not received:
            st.warning("受け取ったメールを入力してください。")
        elif not can_make_request():
            st.warning("リクエストが多すぎます。しばらくしてから再試行してください。")
        else:
            prompt = f"""以下のメールへの返信文を日本語で作成してください。

【受け取ったメール】
{received}

【返信の意図・要点】
{intent or "適切に返信する"}

【トーン】
{tone_email}

【送信者名】
{sender_name or "（名前未指定）"}

【追加内容】
{extra_email or "特になし"}

件名（Re:〜）も含めて、すぐに送れる形式で返信メールを作成してください。"""
            with st.spinner("返信文を生成中..."):
                result = generate(api_key, prompt)
            st.markdown("### 生成された返信文")
            st.markdown(f'<div class="result-box">{html.escape(result)}</div>', unsafe_allow_html=True)


# ── 文章要約 ──
elif tool == "summary":
    st.markdown('<div class="tool-header">📋 文章要約</div>', unsafe_allow_html=True)
    st.markdown('<div class="tool-desc">長い文章を入力すると、指定したスタイルで要約します。</div>', unsafe_allow_html=True)

    text = st.text_area("要約したい文章", height=300, max_chars=10000, placeholder="ここに要約したい文章を貼り付けてください...")
    col1, col2 = st.columns(2)
    with col1:
        summary_length = st.selectbox("要約の長さ", ["3文程度（超短縮）", "5〜7文（短め）", "10文程度（標準）", "箇条書き3点", "箇条書き5〜7点"])
    with col2:
        summary_style = st.selectbox("要約スタイル", ["要点をまとめる", "小学生でもわかるように", "ビジネス向けに簡潔に", "論文・レポート向けに"])

    if st.button("✨ 要約する", type="primary"):
        if not text:
            st.warning("要約したい文章を入力してください。")
        elif not can_make_request():
            st.warning("リクエストが多すぎます。しばらくしてから再試行してください。")
        else:
            prompt = f"""以下の文章を日本語で要約してください。

【要約の長さ】{summary_length}
【スタイル】{summary_style}

【文章】
{text}

上記の条件に従って要約してください。"""
            with st.spinner("要約中..."):
                result = generate(api_key, prompt)
            st.markdown("### 要約結果")
            st.markdown(f'<div class="result-box">{html.escape(result)}</div>', unsafe_allow_html=True)


# ── 文体・トーン調整 ──
elif tool == "tone":
    st.markdown('<div class="tool-header">🎨 文体・トーン調整</div>', unsafe_allow_html=True)
    st.markdown('<div class="tool-desc">文章のトーンや文体を変換します。</div>', unsafe_allow_html=True)

    text = st.text_area("変換したい文章", height=200, max_chars=5000, placeholder="ここに変換したい文章を入力してください...")
    col1, col2 = st.columns(2)
    with col1:
        target_tone = st.selectbox("変換後のトーン", [
            "丁寧語・ビジネス向け（です・ます調）",
            "フォーマル・敬語を多用",
            "カジュアル・フレンドリー",
            "若者言葉・SNS向け",
            "です・ます → だ・である（論文調）",
            "簡潔・箇条書き風",
            "感情的・情熱的",
            "落ち着いた・穏やか",
        ])
    with col2:
        preserve = st.checkbox("意味・内容は変えない", value=True)
        add_explanation = st.checkbox("変更点の説明を追加する", value=False)

    if st.button("✨ 文体を変換する", type="primary"):
        if not text:
            st.warning("変換したい文章を入力してください。")
        elif not can_make_request():
            st.warning("リクエストが多すぎます。しばらくしてから再試行してください。")
        else:
            prompt = f"""以下の文章の文体・トーンを変換してください。

【変換後のトーン】{target_tone}
【意味・内容を保持】{"する" if preserve else "多少変えてもよい"}

【元の文章】
{text}

{"変換後の文章のみ出力してください。" if not add_explanation else "変換後の文章を示した後、主な変更点を箇条書きで説明してください。"}"""
            with st.spinner("変換中..."):
                result = generate(api_key, prompt)
            st.markdown("### 変換結果")
            st.markdown(f'<div class="result-box">{html.escape(result)}</div>', unsafe_allow_html=True)


# ── 日英翻訳 ──
elif tool == "translate":
    st.markdown('<div class="tool-header">🌐 日英翻訳</div>', unsafe_allow_html=True)
    st.markdown('<div class="tool-desc">日本語↔英語の翻訳を行います。</div>', unsafe_allow_html=True)

    direction = st.radio("翻訳方向", ["🇯🇵 日本語 → 🇺🇸 英語", "🇺🇸 英語 → 🇯🇵 日本語"], horizontal=True)
    text = st.text_area("翻訳したい文章", height=200, max_chars=5000, placeholder="ここに翻訳したい文章を入力してください...")

    col1, col2 = st.columns(2)
    with col1:
        trans_tone = st.selectbox("翻訳のスタイル", ["ナチュラル・自然な表現", "フォーマル・ビジネス向け", "カジュアル・口語的", "直訳重視"])
    with col2:
        show_notes = st.checkbox("翻訳メモ・補足を表示", value=False)

    if st.button("✨ 翻訳する", type="primary"):
        if not text:
            st.warning("翻訳したい文章を入力してください。")
        elif not can_make_request():
            st.warning("リクエストが多すぎます。しばらくしてから再試行してください。")
        else:
            src, tgt = ("日本語", "英語") if "日本語 →" in direction else ("英語", "日本語")
            prompt = f"""{src}から{tgt}に翻訳してください。

【スタイル】{trans_tone}

【原文】
{text}

{"翻訳文のみ出力してください。" if not show_notes else "翻訳文を示した後、翻訳の注意点や語句の説明があれば追記してください。"}"""
            with st.spinner("翻訳中..."):
                result = generate(api_key, prompt)
            st.markdown("### 翻訳結果")
            st.markdown(f'<div class="result-box">{html.escape(result)}</div>', unsafe_allow_html=True)


# ── タイトル・見出し生成 ──
elif tool == "title":
    st.markdown('<div class="tool-header">💡 タイトル・見出し生成</div>', unsafe_allow_html=True)
    st.markdown('<div class="tool-desc">内容を入力すると、魅力的なタイトルや見出しを提案します。</div>', unsafe_allow_html=True)

    content_desc = st.text_area("コンテンツの内容・概要", height=150, max_chars=1000,
        placeholder="例: 睡眠の質を改善するための生活習慣について解説する記事。7つの具体的な方法を紹介する。")

    col1, col2 = st.columns(2)
    with col1:
        content_type = st.selectbox("コンテンツの種類", [
            "ブログ記事", "ニュース記事", "SNS投稿", "メール件名",
            "プレゼンスライド", "商品・サービスの説明", "YouTube動画タイトル"
        ])
        num_titles = st.slider("提案数", 3, 10, 5)
    with col2:
        title_style = st.multiselect("含めたいスタイル", [
            "数字を入れる（例: 7つの方法）",
            "疑問形（例: なぜ〜？）",
            "驚き・インパクト重視",
            "SEO重視・キーワード含む",
            "感情に訴える",
            "短くシンプル",
        ], default=["数字を入れる（例: 7つの方法）"])

    keywords_title = st.text_input("含めたいキーワード（任意）", placeholder="例: 睡眠、健康、習慣")

    if st.button("✨ タイトルを生成する", type="primary"):
        if not content_desc:
            st.warning("コンテンツの内容を入力してください。")
        elif not can_make_request():
            st.warning("リクエストが多すぎます。しばらくしてから再試行してください。")
        else:
            styles = "、".join(title_style) if title_style else "バランスよく"
            prompt = f"""以下のコンテンツに対して、魅力的なタイトル・見出しを{num_titles}個提案してください。

【コンテンツの種類】{content_type}
【コンテンツの内容】{content_desc}
【スタイル】{styles}
【キーワード】{keywords_title or "特になし"}

各タイトルに一言コメント（なぜ効果的か）も添えてください。番号付きリストで出力してください。"""
            with st.spinner("タイトルを生成中..."):
                result = generate(api_key, prompt)
            st.markdown("### タイトル候補")
            st.markdown(result)


# ── 文章校正・改善 ──
elif tool == "proofread":
    st.markdown('<div class="tool-header">🔍 文章校正・改善</div>', unsafe_allow_html=True)
    st.markdown('<div class="tool-desc">文章の誤りを指摘し、より良い表現に改善します。</div>', unsafe_allow_html=True)

    text = st.text_area("校正・改善したい文章", height=250, max_chars=5000, placeholder="ここに校正・改善したい文章を入力してください...")

    col1, col2 = st.columns(2)
    with col1:
        check_items = st.multiselect("チェック項目", [
            "誤字・脱字",
            "文法・助詞の誤り",
            "読点・句点の使い方",
            "表現の統一（敬体・常体）",
            "冗長な表現の削除",
            "わかりにくい表現の改善",
            "論理の流れ・構成",
        ], default=["誤字・脱字", "文法・助詞の誤り", "わかりにくい表現の改善"])
    with col2:
        output_format = st.radio("出力形式", [
            "改善済み文章 + 変更点一覧",
            "改善済み文章のみ",
            "変更点の指摘のみ（原文は変更しない）",
        ])

    if st.button("✨ 校正・改善する", type="primary"):
        if not text:
            st.warning("校正したい文章を入力してください。")
        elif not can_make_request():
            st.warning("リクエストが多すぎます。しばらくしてから再試行してください。")
        else:
            checks = "・".join(check_items) if check_items else "総合的に"
            prompt = f"""以下の文章を校正・改善してください。

【チェック項目】{checks}
【出力形式】{output_format}

【文章】
{text}

日本語で出力してください。"""
            with st.spinner("校正・改善中..."):
                result = generate(api_key, prompt)
            st.markdown("### 校正・改善結果")
            st.markdown(result)
