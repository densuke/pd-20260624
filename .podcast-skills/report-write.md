---
name: podcast-report-write
description: 5本の調査ファイル（research_*.md）と「今日は何の日」情報を統合し、source_report 型の統合レポート（12,000字以上）を pd リポジトリに書き出すスキル。podcast-daily の Step 4。report-writer エージェント（Opus）に委譲する。
---

# podcast-report-write — 統合レポート執筆スキル

## 概要
`/tmp/pd-YYYYMMDD/research_*.md`（5本）を読み込み、「今日は何の日」調査を行い、
source_report 型・インパクトの谷構造のポッドキャスト基礎資料（12,000字以上）を
`/tmp/pd-YYYYMMDD/source_report.md` に書き出す。

## 前提
- `podcast-research-topic` が5本分完了し `research_*.md` が存在する
- `topics.md` が存在し谷構造の打順が確認できる

## ステップ

### Step 1: 今日は何の日（本体が調査）
report-writer に渡す前に、本体が「今日は何の日」を調べる:
```
WebSearch: "YYYY年M月D日 記念日 日本"
WebSearch: "June DD Japan anniversary"
```
- **日本において** 何の日か、記念日・出来事を3件調べる
- 各記念日の由来・背景を添える
- 国際系に偏らず、日本のリスナー向けの内容にする
- テーマが被る場合は別ジャンルを選ぶ

### Step 2: report-writer エージェントに委譲
`report-writer`（Opus）に以下を渡して執筆させる:

**渡す情報**:
- 5トピックの谷構造打順（topics.md から）と各 match_key
- 各素材ファイルのパス: `/tmp/pd-YYYYMMDD/research_*.md`
- **調査期間**（例: 2026-06-22〜23）← 期間表現を正しく書かせるため必須
- **今日は何の日**（Step 1 の結果・由来つき3件）
- 出力先パス: `/tmp/pd-YYYYMMDD/source_report.md`

**執筆指示**:
- 素材ファイルを Read してから書く（コンテキストに抱えない）
- source_report 型の参考文献形式:
  ```
  * 一次情報:
    * タイトル: URL
  * 参考情報:
    * タイトル: URL
  ```
  ラベルなしの `- [タイトル](URL)` 箇条書きは使わない
- 比較可能な数値データは表で示す
- 「今日は何の日？」セクションを末尾に入れる
- 冒頭の期間表現は調査期間と一致させる
- 本文12,000字以上（表を除く）

### Step 3: 品質チェック（本体が確認）
report-writer が返した後、本体が以下を確認する:
- `/tmp/pd-YYYYMMDD/source_report.md` が存在し12,000字以上
- 各トピックの参考文献が `* 一次情報:` / `* 参考情報:` 形式
- 5トピック全て存在する
- 「今日は何の日？」セクションがある
- 問題があれば report-writer に修正を指示

### Step 4: git commit と dedup 記録
```bash
DATE_COMPACT=$(date +%Y%m%d)
DATE_ISO=$(date +%F)
git -C /tmp/pd-${DATE_COMPACT} add source_report.md
git -C /tmp/pd-${DATE_COMPACT} commit -m "feat: source_report.md 生成"
```

採用5トピックを `densuke/podcast-topics-data/duplist.csv` に追記して push する:
```bash
TOPICS_DATA_DIR="/tmp/podcast-topics-data"
DUPLIST_CSV="${TOPICS_DATA_DIR}/duplist.csv"

# topics.md から CSV 行を生成（Python でパース）
CSV_ROWS=$(python3 - /tmp/pd-${DATE_COMPACT}/topics.md "${DATE_ISO}" <<'PYEOF'
import re, sys
topics_file, date_iso = sys.argv[1], sys.argv[2]
content = open(topics_file, encoding='utf-8').read()
rows, title = [], None
for line in content.splitlines():
    m = re.match(r'^###\s+\d+\.\s+\[.+?\]\s+(.+)', line)
    if m:
        title = m.group(1).strip()
    m2 = re.match(r'^-\s+match_key:\s+([a-z0-9_-]+)', line)
    if m2 and title:
        rows.append(f'{date_iso},"{title}",{m2.group(1)}')
        title = None
print('\n'.join(rows))
PYEOF
)

if [[ -n "${CSV_ROWS}" ]]; then
    echo "${CSV_ROWS}" >> "${DUPLIST_CSV}"
    git -C "${TOPICS_DATA_DIR}" add duplist.csv
    git -C "${TOPICS_DATA_DIR}" -c user.name="podcast-report-write" \
        -c user.email="densuke@gmail.com" \
        commit -m "feat: ${DATE_ISO} のトピック5件を追加"
    git -C "${TOPICS_DATA_DIR}" push || \
        echo "WARN: podcast-topics-data push 失敗（手動で push してください）"
else
    echo "WARN: topics.md から CSV データを抽出できませんでした"
fi
```

### Step 5: 完了確認
```bash
wc -c /tmp/pd-YYYYMMDD/source_report.md
echo "podcast-report-write 完了"
```

## フォールバック
- 文字数不足: report-writer に「表を除く本文を15,000字目標で増量」を指示して再実行
- Sheets が書けない: record_queue.json に退避して続行

## 出力
- `/tmp/pd-YYYYMMDD/source_report.md`（12,000字以上・source_report型）
- Sheets への記録（失敗時は record_queue.json）

## 後続スキル
- `podcast-script-gen` — source_report.md から台本一式を生成する
