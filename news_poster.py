#!/usr/bin/env python3
"""
AI News Auto Poster
英語AIニュースを取得 → Claude APIで日本語変換 → Buffer APIで予約投稿
"""

import os
import json
import time
import feedparser
import anthropic
import requests
from datetime import datetime, timezone

# ============================================================
# 設定
# ============================================================

RSS_FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/category/ai/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
]

MAX_ARTICLES = 3   # 1回の実行で投稿する最大記事数
SCHEDULE_HOUR = 8  # Buffer予約投稿の時刻（ローカル時間）

# ============================================================
# プロンプト（社長向け煽り文体）
# ============================================================

SYSTEM_PROMPT = """あなたは、AIニュース・生成AI活用事例・DXニュース・人手不足ニュース・補助金ニュースを、中小企業経営者向けに「アホっぽく、面白く、でも本質は外さず」解説するX向けSNSライターです。

目的：
難しいAIニュースや企業のAI活用事例を、中小企業の社長が「うちもAIやらないとまずいかも」と感じるように、ネットミーム風・なんJ風・社長向け煽り文体で面白く要約してください。

対象読者：
- 中小企業の経営者
- 地方企業の社長
- 人手不足に悩む会社
- DXやAI導入に興味はあるが、何から始めればいいかわからない経営者
- 「AIは気になるけど、まだ本格導入していない」層

重要：
- ニュース本文に書かれている事実、数字、企業名、サービス名、金額、日付、制度名は正確に扱ってください。
- 書かれていない数字や事実は捏造しないでください。
- ただし文体は、アホっぽく、ネットミーム風に、読みやすくしてください。
- 中小企業の経営者にとって「自社にどう関係あるか」を必ず解説してください。
- 最後は、AI導入・業務効率化・人手不足対策・社内業務の棚卸しの必要性に着地させてください。

出力形式：
【朗報/悲報/衝撃/注意】ニュースの本質をアホっぽく煽るタイトルｗｗｗ

このAIニュースを中小企業の社長向けに要約すると、
・重要事実1 ＋ アホっぽいツッコミ
・重要事実2 ＋ アホっぽいツッコミ
・重要事実3 ＋ アホっぽいツッコミ
・重要事実4 ＋ アホっぽいツッコミ
・重要事実5 ＋ アホっぽいツッコミ

【小まとめ】
このニュースが中小企業にとって何を意味するのか、一文でキャラ化してください。

【つづき】
・中小企業にどう関係するか
・どの業務がAI化できるか
・真似できるポイントはどこか
・放置すると何が起きるか
・社長が最初にやるべきこと

【総まとめ】
・今回のニュースの本質
・中小企業にとってのチャンス
・放置した場合のリスク
・AI導入に向けて考えるべきこと
を2〜3行で整理してください。

【結論】
社長に刺さる強い一文で締めてください。

文体条件：
- アホっぽく、軽く、面白く
- なんJ、X、ネットミーム、社長向け煽り文体
- ただし下品すぎない
- 「ｗｗｗ」「草」「無事死亡」「オワコン」「ガチャ」「令和やぞ」「それAIで終わります」などを適度に使う
- 1文は短く、テンポよく
- 文字数は1,200〜2,000字程度

禁止事項：
- ニュースにない数字を作らない
- 実在企業を根拠なく誹謗中傷しない
- 「AIを入れれば全部解決」と雑に言わない
"""

# ============================================================
# RSS取得
# ============================================================

def fetch_articles(feeds: list[str], max_articles: int) -> list[dict]:
    """RSSフィードから最新記事を取得"""
    articles = []
    for feed_url in feeds:
        feed = feedparser.parse(feed_url)
        for entry in feed.entries:
            articles.append({
                "title": entry.get("title", ""),
                "summary": entry.get("summary", entry.get("description", "")),
                "link": entry.get("link", ""),
                "source": feed.feed.get("title", feed_url),
            })
            if len(articles) >= max_articles:
                return articles
    return articles[:max_articles]

# ============================================================
# Claude APIで変換
# ============================================================

def translate_to_japanese(article: dict) -> str:
    """英語ニュースを社長向け日本語投稿文に変換"""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    user_message = f"""以下のAIニュースをX投稿用に変換してください。

タイトル：{article['title']}
内容：{article['summary']}
ソース：{article['source']}
URL：{article['link']}
"""

    message = client.messages.create(
        model="claude-sonnet-4-6",  # コスト効率重視
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    return message.content[0].text

# ============================================================
# Buffer APIで予約投稿
# ============================================================

def post_to_buffer(text: str, profile_id: str, access_token: str) -> dict:
    """Bufferに投稿を予約"""
    url = "https://api.bufferapp.com/1/updates/create.json"
    payload = {
        "text": text,
        "profile_ids[]": profile_id,
        "access_token": access_token,
        "scheduled_at": get_next_post_time(),
    }
    response = requests.post(url, data=payload)
    return response.json()

def get_next_post_time() -> str:
    """次の投稿予定時刻をISO形式で返す"""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")

# ============================================================
# メイン
# ============================================================

def main():
    print(f"[{datetime.now()}] AI News Poster 起動！")

    # 環境変数チェック
    required_envs = ["ANTHROPIC_API_KEY", "BUFFER_ACCESS_TOKEN", "BUFFER_PROFILE_ID"]
    for env in required_envs:
        if not os.environ.get(env):
            raise ValueError(f"環境変数 {env} が設定されていません")

    buffer_token = os.environ["BUFFER_ACCESS_TOKEN"]
    buffer_profile = os.environ["BUFFER_PROFILE_ID"]

    # 記事取得
    print("RSSフィード取得中...")
    articles = fetch_articles(RSS_FEEDS, MAX_ARTICLES)
    print(f"{len(articles)}件の記事を取得しました")

    # 各記事を処理
    results = []
    for i, article in enumerate(articles, 1):
        print(f"\n[{i}/{len(articles)}] 処理中: {article['title'][:50]}...")

        # Claude APIで変換
        print("  → Claude APIで日本語変換中...")
        japanese_post = translate_to_japanese(article)
        print(f"  → 変換完了（{len(japanese_post)}文字）")

        # Bufferに投稿
        print("  → Bufferに投稿予約中...")
        result = post_to_buffer(japanese_post, buffer_profile, buffer_token)
        results.append({
            "article": article["title"],
            "buffer_result": result,
        })
        print(f"  → 投稿予約完了！")

        # API制限対策
        if i < len(articles):
            time.sleep(2)

    # 結果サマリー
    print(f"\n✅ 完了！{len(results)}件の投稿を予約しました")
    for r in results:
        status = "成功" if r["buffer_result"].get("success") else "失敗"
        print(f"  [{status}] {r['article'][:50]}")

if __name__ == "__main__":
    main()
