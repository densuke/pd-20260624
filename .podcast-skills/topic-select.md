---
name: podcast-topic-select
description: Linux/OSS トレンドを探索してトピックを選定し、pd-YYYYMMDD リポジトリに topics.md を書き出すスキル。重複チェックは densuke/podcast-topics-data の duplist.csv を使用（Sheets 不要）。谷構造（強→中→弱→中→強）を含む。podcast-daily の Step 2。
---

# podcast-topic-select — トピック選定スキル

## 概要
当日の Linux/OSS トレンドを調査し、重複除外・バランス枠・インパクトの谷構造に従って最終5トピックを選定し、
`/tmp/pd-YYYYMMDD/topics.md` に保存する。

## 前提
- `podcast-repo-init` が完了し `/tmp/pd-YYYYMMDD/` が存在する
- `gh` / `git` が使える（podcast-topics-data clone 用）

## 調査期間の計算
```bash
date '+%Y-%m-%d %A'
```
- **月曜**: 前週土曜〜本日
- **火〜日**: 前日〜本日
- この期間内に一次情報が出たトピックを対象とする

## ステップ

### Step 0.5: 重複チェックリストの取得
`densuke/podcast-topics-data` リポジトリから `duplist.csv` を取得し、直近14日の採用済み match_key を抽出する:

```bash
TOPICS_DATA_DIR="/tmp/podcast-topics-data"
DUPLIST_CSV="${TOPICS_DATA_DIR}/duplist.csv"

# clone または pull
if [[ -d "${TOPICS_DATA_DIR}/.git" ]]; then
    git -C "${TOPICS_DATA_DIR}" pull --ff-only
else
    git clone --depth=1 https://github.com/densuke/podcast-topics-data.git "${TOPICS_DATA_DIR}"
fi

# 直近14日分を抽出
CUTOFF_DATE="$(date -d '14 days ago' +%F 2>/dev/null || date -v-14d +%F)"
RECENT_KEYS=$(tail -n +2 "${DUPLIST_CSV}" | awk -F',' -v cutoff="${CUTOFF_DATE}" \
    '$1 >= cutoff && NF==3 { print $3 }')
echo "重複排除対象 match_key: ${RECENT_KEYS}"
```

取得できない場合は重複チェックをスキップして続行し、末尾に「重複チェック未実施」と明記する。

### Step 1: 検索サイトの確認
`~/work/Agy-Virtual-Office/先進技術リサーチ部/prompts/search-sites.md` を読み込み、
調査対象サイトのリストを取得する。

### Step 2: トレンド探索（候補15〜20本）
主要ソースを WebSearch/WebFetch で軽くさらい、調査期間内に一次情報が出た候補を集める。
各候補に以下のスコアリングを行う（各1〜10点）:
- 鮮度（一次情報の日付が調査期間内か）
- ローカル再現性（読者が手元で試せるか）
- エコシステム影響度
- 技術探求の深さ
- 実務適性
- SNS/コミュニティ話題度

### Step 3: トピック選定（dedup + 谷構造）
1. Step 0.5 の `RECENT_KEYS` に含まれる match_key を持つ候補を除外
2. 残った候補から合計スコア上位を選ぶ
3. **インパクトの谷構造**（強→中→弱→中→強）で5本を配置:
   - 1話【強】: メジャーな新機能/セキュリティ/業界ニュース
   - 2話【中】: 実用的な機能改善/ツール更新
   - 3話【弱】: マイナーバージョン/設定変更/コミュニティ動向
   - 4話【中】: 中程度のセキュリティ/パフォーマンス改善
   - 5話【強】: エコシステムへの大きな影響/OSS文化/重要CVE
4. 各トピックに一意の `match_key`（英小文字ハイフン区切り）を付与

### Step 4: topics.md の書き出し
`/tmp/pd-YYYYMMDD/topics.md` に以下の形式で保存:

```markdown
# topics.md — YYYY-MM-DD

## 採用トピック（谷構造: 強→中→弱→中→強）

### 1. [強] タイトル
- match_key: xxx-yyy-zzz
- 概要: 一文で説明
- 一次ソース: URL
- スコア: 鮮度=N / ローカル再現=N / エコ影響=N / 技術探求=N / 実務適性=N / SNS=N / 合計=N

### 2. [中] ...（同形式）
...（5本分）

## 除外トピック（重複 or スコア不足）
- match_key: 理由
...
```

```bash
DATE_COMPACT=$(date +%Y%m%d)
git -C /tmp/pd-${DATE_COMPACT} add topics.md
git -C /tmp/pd-${DATE_COMPACT} commit -m "feat: topics.md 生成 ($(date +%F), 5トピック)"
```

### Step 5: 完了確認
```bash
cat /tmp/pd-${DATE_COMPACT}/topics.md
echo "podcast-topic-select 完了"
```

## フォールバック
- 候補が5本に満たない場合: 3〜4本でも完成とする（水増ししない）
- podcast-topics-data が clone できない場合: 重複チェックをスキップして続行

## 出力
- `/tmp/pd-YYYYMMDD/topics.md` が生成・コミット済み
- RECENT_KEYS（後続 dedup 用。record フェーズで podcast-topics-data に書き戻す）

## 後続スキル
- `podcast-research-topic` を topics.md の各 match_key に対して呼ぶ（5回）
