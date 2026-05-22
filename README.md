# 🤖 AI News Auto Poster

英語AIニュースを自動取得 → Claude APIで社長向け日本語に変換 → BufferでX自動投稿

## 仕組み

```
毎朝8時（JST）
　↓ GitHub Actionsが自動起動
RSS取得（TechCrunch / VentureBeat / The Verge）
　↓
Claude APIで日本語・煽り文体に変換
　↓
Buffer APIで予約投稿 → X（Twitter）自動投稿
```

## セットアップ手順

### 1. このリポジトリをFork or Clone

```bash
git clone https://github.com/あなたのユーザー名/ai-news-poster.git
cd ai-news-poster
```

### 2. APIキーを3つ取得

| キー | 取得場所 |
|------|---------|
| `ANTHROPIC_API_KEY` | https://console.anthropic.com |
| `BUFFER_ACCESS_TOKEN` | https://buffer.com/developers/apps |
| `BUFFER_PROFILE_ID` | Buffer APIで `/profiles` エンドポイントを叩いて確認 |

#### Buffer Profile IDの確認方法

```bash
curl "https://api.bufferapp.com/1/profiles.json?access_token=あなたのトークン"
```

返ってきたJSONの `"id"` がProfile IDです。

### 3. GitHubにシークレットを登録

GitHubリポジトリ → Settings → Secrets and variables → Actions → New repository secret

| シークレット名 | 値 |
|-------------|-----|
| `ANTHROPIC_API_KEY` | AnthropicのAPIキー |
| `BUFFER_ACCESS_TOKEN` | BufferのAccessToken |
| `BUFFER_PROFILE_ID` | BufferのProfile ID |

### 4. 動作確認（手動実行）

GitHub → Actions → AI News Auto Poster → Run workflow

ログに `✅ 完了！` と表示されれば成功！

---

## カスタマイズ

### 投稿時間を変えたい

`.github/workflows/daily.yml` の cron を変更：

```yaml
# 毎朝9時（JST）にしたい場合 → UTCで0時
- cron: '0 0 * * *'
```

### RSSソースを追加したい

`news_poster.py` の `RSS_FEEDS` リストに追加：

```python
RSS_FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/category/ai/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    # ここに追加
    "https://www.wired.com/feed/category/artificial-intelligence/latest/rss",
]
```

### 投稿件数を変えたい

```python
MAX_ARTICLES = 3  # ここを変更
```

---

## コスト目安

| 項目 | 費用 |
|------|------|
| GitHub Actions | 無料（月2,000分まで） |
| Claude API | 約1〜3円 / 1投稿 |
| Buffer | 無料（3チャンネルまで） |

**1日3投稿で月額 約100〜300円** 程度です。

---

## ファイル構成

```
ai-news-poster/
├── news_poster.py              # メインスクリプト
├── requirements.txt            # 依存パッケージ
├── .github/
│   └── workflows/
│       └── daily.yml           # GitHub Actions設定
└── README.md                   # この説明書
```
